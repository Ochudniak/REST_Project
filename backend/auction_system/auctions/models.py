from django.db import models
from django.utils import timezone
from django.conf import settings


class Auction(models.Model):
    # Dostępne statusy aukcji
    STATUS_CHOICES = [
        ("planned", "Planned"),
        ("active", "Active"),
        ("ended", "Ended"),
    ]

    # Nazwa przedmiotu
    name = models.CharField(max_length=255)

    # Opis aukcji
    description = models.TextField()

    # Kategoria
    category = models.CharField(max_length=100)

    # Cena wywoławcza
    starting_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # Aktualna najwyższa cena
    current_price = models.DecimalField(max_digits=10, decimal_places=2)

    # Data rozpoczęcia
    start_date = models.DateTimeField()

    # Data zakończenia
    end_date = models.DateTimeField()

    winner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="won_auctions",
        null=True,
        blank=True,
    )

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="auctions",
        null=True,
        blank=True,
    )

    is_resolved = models.BooleanField(default=False)

    # Status aukcji
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="planned")

    def __str__(self):
        return self.name

    def update_status(self):
        now = timezone.now()
        bids = Bid.objects.all().filter(auction=self, created_at__lt=self.end_date)

        if now < self.start_date:
            new_status = "planned"
        elif now >= self.end_date:
            new_status = "ended"
        else:
            new_status = "active"

        if self.status != new_status:
            self.status = new_status
            self.save(update_fields=["status"])

        if self.status == "ended" and self.is_resolved == False:
            highest_bid = bids.order_by("-amount").first()
            self.is_resolved = True
            if highest_bid is not None:
                self.winner = highest_bid.bidder
            self.save(update_fields=["winner", "is_resolved"])


class Bid(models.Model):
    auction = models.ForeignKey(Auction, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    bidder = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="bids",
        null=True,
        blank=True,
        )

    def __str__(self):
        return f"{self.auction} - {self.amount}"
