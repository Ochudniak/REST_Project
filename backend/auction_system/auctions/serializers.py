from rest_framework import serializers
from .models import Auction, Bid

# Serializer zmienia model Auction na JSON i odwrotnie
class AuctionSerializer(serializers.ModelSerializer):
    class Meta:
        # Model, z którego korzysta serializer
        model = Auction

        # Wszystkie pola modelu mają być widoczne w API
        fields = "__all__"
        read_only_fields = ["current_price", "owner", "winner", "is_resolved", "status"]

    def validate(self, data):
        protected_fields = ["starting_price", "category"]

        if self.instance is not None:
            if self.instance.status == "ended":
                raise serializers.ValidationError("Aukcja jest zakończona.")

            if self.instance.status == "active":
                protected_fields.extend(["end_date", "start_date"])
                for field in protected_fields:
                    org_field = getattr(self.instance, field)
                    data_field = data.get(field, org_field)
                    if org_field != data_field and data_field is not None:
                        raise serializers.ValidationError({field: "Nie możesz edytować tego pola."})

            start_date = data.get("start_date", self.instance.start_date)
            end_date = data.get("end_date", self.instance.end_date)
        else:
            start_date = data.get("start_date")
            end_date = data.get("end_date")

        if start_date and end_date and start_date >= end_date:
            raise serializers.ValidationError(
                "Data rozpoczęcia musi być wcześniejsza niż data zakończenia."
            )

        return data

    def create(self, validated_data):
        validated_data["current_price"] = validated_data["starting_price"]
        return Auction.objects.create(**validated_data)


class BidSerializer(serializers.ModelSerializer):
    class Meta:
        model = Bid
        fields = "__all__"
        read_only_fields = ["auction", "bidder", "created_at"]
