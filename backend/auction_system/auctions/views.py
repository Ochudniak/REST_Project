from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db import transaction
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError
from users.authentication import KeycloakAuthentication

from .models import Auction, Bid
from .serializers import AuctionSerializer, BidSerializer
from .permissions import IsOwnerOrReadOnly


def update_auctions():
    for auction in Auction.objects.all():
        auction.update_status()


class AuctionListCreateView(generics.ListCreateAPIView):
    authentication_classes = [TokenAuthentication, KeycloakAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = AuctionSerializer

    def perform_create(self, serializer):
        serializer.save(owner = self.request.user)
    
    def get_queryset(self):
        update_auctions()

        queryset = Auction.objects.all()

        category = self.request.query_params.get("category")
        status_param = self.request.query_params.get("status")

        if category:
            queryset = queryset.filter(category=category)

        if status_param:
            queryset = queryset.filter(status=status_param)

        return queryset

class AuctionDetailView(generics.RetrieveUpdateDestroyAPIView):
    authentication_classes = [TokenAuthentication, KeycloakAuthentication]
    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]
    serializer_class = AuctionSerializer

    def perform_destroy(self, instance):
        if instance.status != "planned":
            raise ValidationError({"message": "Moge usuwac tylko zaplanowane aukcje."})

        instance.delete()

    def get_queryset(self):
        update_auctions()
        return Auction.objects.all()

# Widok do obsługi listowania i składania ofert
# (obsługa `GET /auctions/{id}/bids` i `POST /auctions/{id}/bids`)
class BidListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, auction_id):
        auction = get_object_or_404(Auction, id=auction_id)

        bids = Bid.objects.filter(auction=auction).order_by("-created_at")

        serializer = BidSerializer(bids, many=True)

        return Response(serializer.data, status=status.HTTP_200_OK)

    @transaction.atomic
    def post(self, request, auction_id):
        auction = get_object_or_404(
            Auction.objects.select_for_update(), 
            id=auction_id
        )

        auction.update_status()

        serializer = BidSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        amount = serializer.validated_data["amount"]

        # aukcja nie jest aktywna
        if auction.status != "active":
            return Response(
                {"detail": "Aukcja nie jest aktywna."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # oferta za niska
        has_bids = Bid.objects.filter(auction=auction).exists()

        if not has_bids:
            if auction.starting_price > amount:
                return Response(
                    {"detail": "Oferta niższa od ceny wywoławczej."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            if auction.current_price >= amount:
                return Response(
                    {"detail": "Użytkownik nie przebił największego bidu."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        if auction.owner == request.user:
            return Response({"message": "Nie mozesz licytowc swojej aukcji."}, status=status.HTTP_403_FORBIDDEN)

        bid = serializer.save(auction=auction, bidder=request.user)

        auction.current_price = amount
        auction.save(update_fields=["current_price"])

        return Response(BidSerializer(bid).data, status=status.HTTP_201_CREATED)


