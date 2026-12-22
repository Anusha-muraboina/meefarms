from django.db import models

# Create your models here.
from decimal import Decimal

from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator


class Coupon(models.Model):

    DISCOUNT_TYPE_CHOICES = [
        ("flat", "Flat Amount"),
        ("percentage", "Percentage"),
    ]

    # Null farmhouse = coupon can be used for all farmhouses
    farmhouse = models.ForeignKey(
        "farmhouse.Farmhouse",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="coupons"
    )

    title = models.CharField(
        max_length=150,
        help_text="Example: New Year Offer"
    )

    code = models.CharField(
        max_length=30,
        unique=True
    )

    discount_type = models.CharField(
        max_length=20,
        choices=DISCOUNT_TYPE_CHOICES,
        default="percentage"
    )

    discount_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.00"))
        ],
        help_text="Example: 20 = 20% or 1500 = ₹1500"
    )

    min_booking_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[
            MinValueValidator(Decimal("0.00"))
        ]
    )

    max_discount_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(Decimal("0.00"))
        ],
        help_text="Maximum discount for percentage coupons"
    )

    start_date = models.DateField()

    end_date = models.DateField()

    usage_limit = models.PositiveIntegerField(
        default=0,
        help_text="0 = Unlimited usage"
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = ["-created_at"]

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.end_date < self.start_date:
            raise ValidationError(
                "End date cannot be before start date."
            )

        if (
            self.discount_type == "percentage"
            and self.discount_value > Decimal("100")
        ):
            raise ValidationError(
                "Percentage discount cannot exceed 100%."
            )

    def is_valid(self):
        today = timezone.localdate()

        return (
            self.is_active
            and self.start_date <= today <= self.end_date
            and (
                self.usage_limit == 0
                or self.total_usage < self.usage_limit
            )
        )

    @property
    def total_usage(self):
        return self.usages.aggregate(
            total=models.Sum("usage_count")
        )["total"] or 0

    def calculate_discount(self, amount):

        amount = Decimal(amount)

        if amount <= Decimal("0.00"):
            return Decimal("0.00")

        if amount < self.min_booking_amount:
            return Decimal("0.00")

        if self.discount_type == "percentage":

            discount = (
                amount * self.discount_value
            ) / Decimal("100")

            if self.max_discount_amount:
                discount = min(
                    discount,
                    self.max_discount_amount
                )

        else:

            discount = self.discount_value

        return min(
            discount,
            amount
        ).quantize(
            Decimal("0.01")
        )

    def __str__(self):
        return f"{self.title} ({self.code})"


# ============================================================
# COUPON USAGE
# ============================================================

class CouponUsage(models.Model):

    coupon = models.ForeignKey(
        Coupon,
        on_delete=models.CASCADE,
        related_name="usages"
    )

    user = models.ForeignKey(
        "user.User",
        on_delete=models.CASCADE,
        related_name="coupon_usages"
    )

    usage_count = models.PositiveIntegerField(
        default=0
    )

    first_used_at = models.DateTimeField(
        auto_now_add=True
    )

    last_used_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["coupon", "user"],
                name="unique_coupon_user_usage"
            )
        ]

    def __str__(self):
        return (
            f"{self.user.username} - "
            f"{self.coupon.code} - "
            f"{self.usage_count}"
        )