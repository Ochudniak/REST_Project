from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import connections
from django.test import TransactionTestCase, skipUnlessDBFeature
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from .models import Auction, Bid

User = get_user_model()
STARTING_PRICE = Decimal("100.00")


def create_auction(owner, **overrides):
    now = timezone.now()
    defaults = {
        "name": "Telefon",
        "description": "Opis",
        "category": "elektronika",
        "starting_price": STARTING_PRICE,
        "current_price": STARTING_PRICE,
        "start_date": now - timedelta(days=1),
        "end_date": now + timedelta(days=1),
    }
    return Auction.objects.create(owner=owner, **(defaults | overrides))


class AuctionApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(username="owner")
        cls.other_user = User.objects.create_user(username="other")
        cls.auction = create_auction(cls.owner)

    def setUp(self):
        self.client.force_authenticate(self.owner)
        self.list_url = reverse("auction-list-create")
        self.detail_url = reverse("auction-detail", args=[self.auction.pk])

    def test_create_auction(self):
        response = self.client.post(
            self.list_url,
            {
                "name": "Laptop",
                "description": "Opis laptopa",
                "category": "elektronika",
                "starting_price": "200.00",
                "start_date": self.auction.start_date.isoformat(),
                "end_date": self.auction.end_date.isoformat(),
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        auction = Auction.objects.get(pk=response.data["id"])
        self.assertEqual(auction.name, "Laptop")
        self.assertEqual(auction.owner, self.owner)
        self.assertEqual(auction.starting_price, Decimal("200.00"))
        self.assertEqual(auction.current_price, auction.starting_price)

    def test_create_auction_rejects_end_at_or_before_start(self):
        start = self.auction.start_date
        for end in (start, start - timedelta(seconds=1)):
            with self.subTest(end=end):
                response = self.client.post(
                    self.list_url,
                    {
                        "name": "Laptop",
                        "description": "Opis",
                        "category": "elektronika",
                        "start_date": start.isoformat(),
                        "end_date": end.isoformat(),
                    },
                    format="json",
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("non_field_errors", response.data)
                self.assertEqual(Auction.objects.count(), 1)

    def test_list_auctions(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in response.data], [self.auction.pk])

    def test_filter_auctions_by_status(self):
        create_auction(
            self.owner,
            start_date=self.auction.end_date,
            end_date=self.auction.end_date + timedelta(days=1),
        )
        response = self.client.get(self.list_url, {"status": "active"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in response.data], [self.auction.pk])

    def test_filter_auctions_by_category(self):
        create_auction(self.owner, category="motoryzacja")
        response = self.client.get(self.list_url, {"category": self.auction.category})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in response.data], [self.auction.pk])

    def test_other_user_can_read_auction(self):
        self.client.force_authenticate(self.other_user)
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.auction.pk)
        self.assertEqual(response.data["name"], self.auction.name)

    def test_other_user_cannot_edit_or_delete_auction(self):
        self.client.force_authenticate(self.other_user)
        response = self.client.patch(self.detail_url, {"name": "Nowa"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(
            self.client.delete(self.detail_url).status_code, status.HTTP_403_FORBIDDEN
        )
        self.assertEqual(Auction.objects.get(pk=self.auction.pk).name, self.auction.name)

    def test_owner_can_rename_active_auction(self):
        response = self.client.patch(self.detail_url, {"name": "Nowa"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.auction.refresh_from_db()
        self.assertEqual(self.auction.name, "Nowa")

    def test_owner_cannot_edit_protected_fields_of_active_auction(self):
        changes = {
            "category": "motoryzacja",
            "starting_price": "200.00",
            "start_date": (self.auction.start_date - timedelta(hours=1)).isoformat(),
            "end_date": (self.auction.end_date + timedelta(hours=1)).isoformat(),
        }
        for field, value in changes.items():
            with self.subTest(field=field):
                response = self.client.patch(self.detail_url, {field: value}, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field, response.data)

    def test_owner_cannot_edit_ended_auction(self):
        self.auction.end_date = self.auction.start_date + timedelta(hours=1)
        self.auction.save(update_fields=["end_date"])
        response = self.client.patch(self.detail_url, {"name": "Nowa"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("non_field_errors", response.data)

    def test_owner_can_delete_planned_auction(self):
        self.auction.start_date = self.auction.end_date - timedelta(hours=1)
        self.auction.save(update_fields=["start_date"])
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Auction.objects.filter(pk=self.auction.pk).exists())

    def test_owner_cannot_delete_active_auction(self):
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(Auction.objects.filter(pk=self.auction.pk).exists())


class AuctionStatusTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(username="owner")
        cls.auction = create_auction(cls.owner)

    def test_status_changes_at_start_and_end(self):
        for moment, expected in [
            (self.auction.start_date - timedelta(seconds=1), "planned"),
            (self.auction.start_date, "active"),
            (self.auction.end_date, "ended"),
        ]:
            with self.subTest(status=expected), patch(
                "auctions.models.timezone.now", return_value=moment
            ):
                self.auction.update_status()
                self.auction.refresh_from_db()
                self.assertEqual(self.auction.status, expected)

    def test_ended_auction_without_bids_has_no_winner(self):
        with patch("auctions.models.timezone.now", return_value=self.auction.end_date):
            self.auction.update_status()
        self.auction.refresh_from_db()
        self.assertTrue(self.auction.is_resolved)
        self.assertIsNone(self.auction.winner)

    def test_highest_bid_before_end_wins(self):
        winner = User.objects.create_user(username="winner")
        other = User.objects.create_user(username="bidder")
        for bidder, amount, moment in [
            (winner, "160.00", self.auction.end_date - timedelta(minutes=2)),
            (other, "150.00", self.auction.end_date - timedelta(minutes=1)),
            (other, "200.00", self.auction.end_date),
        ]:
            with patch("auctions.models.timezone.now", return_value=moment):
                Bid.objects.create(auction=self.auction, bidder=bidder, amount=amount)

        with patch("auctions.models.timezone.now", return_value=self.auction.end_date):
            self.auction.update_status()
        self.auction.refresh_from_db()
        self.assertTrue(self.auction.is_resolved)
        self.assertEqual(self.auction.winner, winner)


class BiddingTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(username="owner")
        cls.bidder = User.objects.create_user(username="bidder")
        cls.auction = create_auction(cls.owner)

    def setUp(self):
        self.client.force_authenticate(self.bidder)
        self.url = reverse("auction-bid", args=[self.auction.pk])

    def test_create_bid_updates_current_price(self):
        response = self.client.post(self.url, {"amount": "150.00"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        bid = Bid.objects.get(auction=self.auction)
        self.assertEqual(bid.amount, Decimal("150.00"))
        self.assertEqual(bid.bidder, self.bidder)
        self.auction.refresh_from_db()
        self.assertEqual(self.auction.current_price, bid.amount)

    def test_wrong_amount_format(self):
        response = self.client.post(self.url, {"amount": "abcd"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("amount", response.data)

    def test_first_bid_below_starting_price_is_rejected(self):
        response = self.client.post(self.url, {"amount": "90.00"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Bid.objects.filter(auction=self.auction).exists())

    def test_first_bid_can_equal_starting_price(self):
        response = self.client.post(self.url, {"amount": "100.00"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Bid.objects.get(auction=self.auction).amount, STARTING_PRICE)

    def test_equal_or_lower_bid_leaves_price_and_bids_intact(self):
        response = self.client.post(self.url, {"amount": "150.00"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        for amount in ("150.00", "120.00"):
            with self.subTest(amount=amount):
                response = self.client.post(self.url, {"amount": amount}, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(Bid.objects.filter(auction=self.auction).count(), 1)
                self.auction.refresh_from_db()
                self.assertEqual(self.auction.current_price, Decimal("150.00"))

    def test_higher_bid_replaces_current_price(self):
        response = self.client.post(self.url, {"amount": "150.00"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        other = User.objects.create_user(username="other")
        self.client.force_authenticate(other)
        response = self.client.post(self.url, {"amount": "160.00"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        bid = Bid.objects.get(pk=response.data["id"])
        self.assertEqual(bid.auction, self.auction)
        self.assertEqual(bid.bidder, other)
        self.assertEqual(bid.amount, Decimal("160.00"))
        self.auction.refresh_from_db()
        self.assertEqual(self.auction.current_price, bid.amount)

    def test_cannot_bid_before_start_or_after_end(self):
        for moment in (self.auction.start_date - timedelta(seconds=1), self.auction.end_date):
            with self.subTest(moment=moment), patch(
                "auctions.models.timezone.now", return_value=moment
            ):
                response = self.client.post(self.url, {"amount": "150.00"}, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertFalse(Bid.objects.filter(auction=self.auction).exists())

    def test_owner_cannot_bid_on_own_auction(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(self.url, {"amount": "100.00"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Bid.objects.filter(auction=self.auction).exists())

    def test_anonymous_user_cannot_bid(self):
        response = APIClient().post(self.url, {"amount": "150.00"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(Bid.objects.filter(auction=self.auction).exists())

    def test_list_returns_only_this_auctions_bids_newest_first(self):
        now = timezone.now()
        other_auction = create_auction(self.owner)
        with patch("auctions.models.timezone.now", return_value=now - timedelta(minutes=1)):
            older_bid = Bid.objects.create(auction=self.auction, bidder=self.bidder, amount="100.00")
        with patch("auctions.models.timezone.now", return_value=now):
            newer_bid = Bid.objects.create(auction=self.auction, bidder=self.bidder, amount="120.00")
            Bid.objects.create(auction=other_auction, bidder=self.bidder, amount="130.00")

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([bid["id"] for bid in response.data], [newer_bid.pk, older_bid.pk])


class ConcurrentBiddingTests(TransactionTestCase):
    @skipUnlessDBFeature("has_select_for_update")
    def test_two_simultaneous_bids(self):
        owner = User.objects.create_user(username="owner")
        bidders = [User.objects.create_user(username=name) for name in ("first", "second")]
        auction = create_auction(owner, status="active")
        url = reverse("auction-bid", args=[auction.pk])
        barrier = Barrier(2)

        def place_bid(bidder):
            try:
                client = APIClient()
                client.force_authenticate(bidder)
                barrier.wait(timeout=10)
                return client.post(url, {"amount": "110.00"}, format="json").status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(place_bid, bidders))

        self.assertCountEqual(results, [status.HTTP_201_CREATED, status.HTTP_400_BAD_REQUEST])
        bid = Bid.objects.get(auction=auction)
        self.assertIn(bid.bidder, bidders)
        self.assertEqual(bid.amount, Decimal("110.00"))
        auction.refresh_from_db()
        self.assertEqual(auction.current_price, bid.amount)
