from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from .models import Booking
from farmhouse.models import Farmhouse


class BookingCreateSerializer(serializers.Serializer):

    farmhouse = serializers.PrimaryKeyRelatedField(
        queryset=Farmhouse.objects.filter(is_active=True)
    )

    check_in = serializers.DateField()

    check_out = serializers.DateField()

    extra_guest_count = serializers.IntegerField(
        required=False,
        default=0,
        min_value=0,
        max_value=5
    )

    payment_method = serializers.ChoiceField(
        choices=[
            ("farmhouse", "Pay at Farmhouse"),
            ("partial_razorpay", "Pay 30% via Razorpay"),
            ("full_razorpay", "Full Payment via Razorpay"),
        ]
    )

    coupon_code = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True
    )

    special_requests = serializers.CharField(
        required=False,
        allow_blank=True
    )

    def validate(self, attrs):

        check_in = attrs["check_in"]
        check_out = attrs["check_out"]

        today = timezone.localdate()

        if check_in < today:
            raise serializers.ValidationError({
                "check_in": "Check-in cannot be in the past."
            })

        if check_out <= check_in:
            raise serializers.ValidationError({
                "check_out": "Check-out must be after check-in."
            })

        return attrs
    
    
    

class BookingSerializer(
    serializers.ModelSerializer
):

    farmhouse_name = serializers.CharField(
        source="farmhouse.name",
        read_only=True
    )

    nights = serializers.IntegerField(
        read_only=True
    )

    class Meta:

        model = Booking

        fields = [
            "booking_id",

            "farmhouse",
            "farmhouse_name",

            "check_in",
            "check_out",

            "nights",

            "sub_total",
            "disc_price",
            "tax_price",
            "total_amount",

            "advance_amount",
            "remaining_amount",
            
            "actual_payment_method",

            "payment_method",
            "payment_status",

            "status",

            "transaction_id",
            "payment_id",

            "special_requests",

            "created_at",
        ]

        read_only_fields = [
            "booking_id",
            "farmhouse_name",
            "nights",
            "sub_total",
            "disc_price",
            "tax_price",
            "total_amount",
            "advance_amount",
            "remaining_amount",
            "payment_status",
            "actual_payment_method",
            "status",
            "transaction_id",
            "payment_id",
            "created_at",
        ]
        
        
        
        
        



class UserBookingListSerializer(serializers.ModelSerializer):
    farmhouse_name = serializers.CharField(
        source="farmhouse.name",
        read_only=True
    )

    # FIX: Do not specify source="farmhouse_id"
    farmhouse_id = serializers.IntegerField(read_only=True)

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True
    )

    payment_status_display = serializers.CharField(
        source="get_payment_status_display",
        read_only=True
    )

    payment_method_display = serializers.CharField(
        source="get_payment_method_display",
        read_only=True
    )

    nights = serializers.IntegerField(read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "booking_id",
            "farmhouse_id",
            "farmhouse_name",
            "check_in",
            "check_out",
            "check_in_time",
            "nights",
            "sub_total",
            "disc_price",
            "tax_price",
            "total_amount",
            "advance_amount",
            "remaining_amount",
            "payment_method",
            "payment_method_display",
            "payment_status",
            "payment_status_display",
            "status",
            "status_display",
            "created_at",
        ]
        read_only_fields = fields





# from rest_framework import serializers
from django.db import transaction
from django.core.exceptions import ValidationError

from .models import Booking, CancelReason, OrderCancelComment


class CancelReasonSerializer(serializers.ModelSerializer):
    class Meta:
        model = CancelReason
        fields = [
            "id",
            "reason",
        ]
        read_only_fields = ["id"]


class OrderCancelCommentSerializer(serializers.ModelSerializer):
    reason_text = serializers.CharField(
        source="reason.reason",
        read_only=True,
    )
    booking_id = serializers.CharField(
        source="booking.booking_id",
        read_only=True,
    )
    user_name = serializers.SerializerMethodField()

    class Meta:
        model = OrderCancelComment
        fields = [
            "id",
            "booking_id",
            "user",
            "user_name",
            "reason",
            "reason_text",
            "comment",
            "timestamp",
        ]
        read_only_fields = [
            "id",
            "user",
            "timestamp",
        ]

    def get_user_name(self, obj):
        if obj.user:
            return obj.user.get_username()
        return None


class BookingCancellationSerializer(serializers.Serializer):
    booking_id = serializers.CharField()
    reason = serializers.PrimaryKeyRelatedField(
        queryset=CancelReason.objects.filter(is_active=True)
    )
    comment = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=2000,
    )

    def validate_booking_id(self, value):
        request = self.context.get("request")

        if not request or not request.user.is_authenticated:
            raise serializers.ValidationError(
                "Authentication is required."
            )

        try:
            booking = Booking.objects.get(
                booking_id=value,
                user=request.user,
            )
        except Booking.DoesNotExist:
            raise serializers.ValidationError(
                "Booking not found."
            )

        if booking.status in ["cancelled", "completed"]:
            raise serializers.ValidationError(
                "This booking cannot be cancelled."
            )

        return value

    def create(self, validated_data):
        request = self.context["request"]

        with transaction.atomic():
            booking = Booking.objects.select_for_update().get(
                booking_id=validated_data["booking_id"],
                user=request.user,
            )

            if booking.status in ["cancelled", "completed"]:
                raise serializers.ValidationError({
                    "booking_id": "This booking cannot be cancelled."
                })

            try:
                booking.cancel_booking(
                    user=request.user,
                    reason=validated_data["reason"],
                    comment=validated_data.get("comment", ""),
                )
            except ValidationError as exc:
                raise serializers.ValidationError({
                    "booking_id": exc.messages
                })

            return OrderCancelComment.objects.filter(
                booking=booking,
                user=request.user,
            ).order_by("-timestamp").first()
