from django.db import models

# Create your models here.
from decimal import Decimal

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.utils.html import mark_safe

from farmhouse.models import Farmhouse
from user.models import User


class Rating(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="ratings"
    )

    farmhouse = models.ForeignKey(
        Farmhouse,
        on_delete=models.CASCADE,
        related_name="ratings"
    )

    rating = models.DecimalField(
        max_digits=2,
        decimal_places=1,
        validators=[
            MinValueValidator(Decimal("1.0")),
            MaxValueValidator(Decimal("5.0")),
        ]
    )

    review = models.TextField(blank=True)

    anonymous = models.BooleanField(default=False)

    active = models.BooleanField(default=True)

    created_at = models.DateTimeField(default=timezone.now)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "farmhouse"],
                name="unique_user_farmhouse_rating"
            )
        ]

    def display_stars(self):
        full_stars = int(self.rating)
        has_half_star = (
            self.rating - Decimal(full_stars)
        ) >= Decimal("0.5")

        empty_stars = (
            5 - full_stars - (1 if has_half_star else 0)
        )

        html = (
            '<i class="fas fa-star"></i>' * full_stars
            + (
                '<i class="fas fa-star-half-alt"></i>'
                if has_half_star else ""
            )
            + '<i class="far fa-star"></i>' * empty_stars
        )

        return mark_safe(html)

    def __str__(self):
        return f"{self.farmhouse} - {self.rating} stars"


class RatingImage(models.Model):
    rating = models.ForeignKey(
        Rating,
        on_delete=models.CASCADE,
        related_name="images"
    )

    photo = models.ImageField(upload_to="ratings/")

    active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"Rating image - {self.rating_id}"