from rest_framework import serializers

from .models import (
    Farmhouse,
    FarmImage,
    Amenity,
    FarmAmenity,
    FarmPricing,
    Offer,
    PropertyRule,
    ThingToCarry,
    CancellationPolicy,
)


class FarmImageSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = FarmImage
        fields = [
            "id",
            "image_url",
            "title",
            "alt_text",
            "order",
        ]

    def get_image_url(self, obj):
        if not obj.image:
            return None

        request = self.context.get("request")

        if request:
            return request.build_absolute_uri(obj.image.url)

        return obj.image.url


class AmenitySerializer(serializers.ModelSerializer):

    class Meta:
        model = Amenity
        fields = [
            "id",
            "name",
            "icon",
            "description",
        ]


class FarmAmenitySerializer(serializers.ModelSerializer):
    amenity = AmenitySerializer(read_only=True)

    class Meta:
        model = FarmAmenity
        fields = [
            "id",
            "amenity",
        ]


class FarmPricingSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmPricing
        fields = [
            "weekday_price",
            "weekend_price",
            "extra_guest_price",
            "tax_rate",
            "weekend_days",
        ]


class OfferSerializer(serializers.ModelSerializer):

    class Meta:
        model = Offer
        fields = [
            "id",
            "name",
            "description",
            "start_date",
            "end_date",
            "offer_price",
            "is_active",
        ]


class PropertyRuleSerializer(serializers.ModelSerializer):

    class Meta:
        model = PropertyRule
        fields = [
            "id",
            "title",
            "description",
            "icon",
        ]


class ThingToCarrySerializer(serializers.ModelSerializer):

    class Meta:
        model = ThingToCarry
        fields = [
            "id",
            "name",
            "icon",
        ]


class CancellationPolicySerializer(serializers.ModelSerializer):

    class Meta:
        model = CancellationPolicy
        fields = [
            "title",
            "description",
            "refund_percentage",
            "is_active",
        ]


# --------------------------------------------------
# FARMHOUSE LIST API
# --------------------------------------------------

class FarmhouseListSerializer(serializers.ModelSerializer):

    image_url = serializers.SerializerMethodField()
    weekday_price = serializers.SerializerMethodField()
    weekend_price = serializers.SerializerMethodField()

    class Meta:
        model = Farmhouse
        fields = [
            "id",
            "name",
            "slug",
            "short_description",
            "location",
            "city",
            "state",
            "max_guests",
            "bedrooms",
            "bathrooms",
            "property_size",
            "image_url",
            "weekday_price",
            "weekend_price",
            "is_featured",
        ]

    def get_image_url(self, obj):
        if not obj.image:
            return None

        request = self.context.get("request")

        if request:
            return request.build_absolute_uri(obj.image.url)

        return obj.image.url

    def get_weekday_price(self, obj):
        try:
            return obj.pricing.weekday_price
        except FarmPricing.DoesNotExist:
            return None

    def get_weekend_price(self, obj):
        try:
            return obj.pricing.weekend_price
        except FarmPricing.DoesNotExist:
            return None


# --------------------------------------------------
# FARMHOUSE DETAIL API
# --------------------------------------------------

class FarmhouseDetailSerializer(serializers.ModelSerializer):

    image_url = serializers.SerializerMethodField()

    gallery = FarmImageSerializer(
        source="images",
        many=True,
        read_only=True
    )

    amenities = FarmAmenitySerializer(
        source="farm_amenities",
        many=True,
        read_only=True
    )

    pricing = FarmPricingSerializer(
        read_only=True
    )

    offers = OfferSerializer(
        many=True,
        read_only=True
    )

    rules = PropertyRuleSerializer(
        source="rules",
        many=True,
        read_only=True
    )

    things_to_carry = ThingToCarrySerializer(
        many=True,
        read_only=True
    )

    cancellation_policy = CancellationPolicySerializer(
        read_only=True
    )

    class Meta:
        model = Farmhouse

        fields = [
            "id",
            "name",
            "slug",
            "short_description",
            "description",
            "location",
            "address",
            "city",
            "state",

            "max_guests",
            "bedrooms",
            "bathrooms",
            "property_size",

            "image_url",
            "gallery",

            "amenities",
            "pricing",
            "offers",
            "rules",
            "things_to_carry",
            "cancellation_policy",

            "meta_title",
            "meta_description",
            "meta_keywords",

            "map_embed",

            "is_active",
            "is_featured",

            "created_at",
            "updated_at",
        ]

    def get_image_url(self, obj):
        if not obj.image:
            return None

        request = self.context.get("request")

        if request:
            return request.build_absolute_uri(obj.image.url)

        return obj.image.url