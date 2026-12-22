from django.db import models

# Create your models here.
from decimal import Decimal

from django.db import models
from django.conf import settings
from django.core.validators import (
    MinValueValidator,
    MaxValueValidator,
)
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.text import slugify



from django.db import models


class HeroSlides(models.Model):

    title = models.CharField(
        max_length=200,
        blank=True
    )

    image = models.ImageField(
        upload_to="hero_slides/"
    )

    alt_text = models.CharField(
        max_length=255,
        blank=True
    )

    order = models.PositiveIntegerField(
        default=0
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
        ordering = ["order", "-created_at"]
        verbose_name = "Hero Slide"
        verbose_name_plural = "Hero Slides"

    def __str__(self):
        return self.title or f"Hero Slide {self.pk}"

# ============================================================
# AMENITIES
# ============================================================

class Amenity(models.Model):
    name = models.CharField(
        max_length=150
    )

    icon = models.CharField(
        max_length=100,
        default="fas fa-check"
    )

    description = models.CharField(
        max_length=255,
        blank=True
    )

    is_active = models.BooleanField(
        default=True
    )

    order = models.PositiveIntegerField(
        default=0
    )

    class Meta:
        ordering = [
            "order",
            "name"
        ]

    def __str__(self):
        return self.name



# ============================================================
# PROPERTY RULES
# ============================================================

class PropertyRule(models.Model):

    # farmhouse = models.ForeignKey(
    #     Farmhouse,
    #     on_delete=models.CASCADE,
    #     related_name="rules"
    # )

    title = models.CharField(
        max_length=250
    )



    icon = models.CharField(
        
        
        max_length=100,
        default="fas fa-circle-check"
    )

    is_active = models.BooleanField(
        default=True
    )

    order = models.PositiveIntegerField(
        default=0
    )

    class Meta:
        ordering = [
            "order"
        ]

    def __str__(self):
        return self.title


# ============================================================
# THINGS TO CARRY
# ============================================================

class HealthySafety(models.Model):

    name = models.CharField(
        max_length=150
    )

    icon = models.CharField(
        max_length=100,
        default="fas fa-check"
    )

    is_active = models.BooleanField(
        default=True
    )

    order = models.PositiveIntegerField(
        default=0
    )

    class Meta:
        ordering = [
            "order"
        ]

    def __str__(self):
        return self.name


# ============================================================
# CANCELLATION POLICY
# ============================================================

class CancellationPolicy(models.Model):

    title = models.CharField(
        max_length=200,
        default="Cancellation Policy"
    )

  
    refund_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[
            MinValueValidator(
                Decimal("0.00")
            ),
            MaxValueValidator(
                Decimal("100.00")
            )
        ]
    )

    is_active = models.BooleanField(
        default=True
    )

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title

# ============================================================
# FARMHOUSE / PROPERTY
# ============================================================

class Farmhouse(models.Model):

    name = models.CharField(
        max_length=200
    )

    slug = models.SlugField(
        max_length=220,
        unique=True,
        blank=True
    )

    short_description = models.CharField(
        max_length=300,
        blank=True
    )

    description = models.TextField(
        blank=True
    )

    location = models.CharField(
        max_length=255,
            blank=True,
    null=True,
    )

    address = models.TextField(
        blank=True
    )
    
    
    
    check_in_time = models.TimeField(
        default="13:00",
        help_text="Guest check-in time"
    )

    check_out_time = models.TimeField(
        default="11:00",
        help_text="Guest check-out time"
    )
    

    # city = models.CharField(
    #     max_length=100,
    #     blank=True
    # )

    # state = models.CharField(
    #     max_length=100,
    #     blank=True
    # )

    # ========================================================
    # SEO
    # ========================================================

    meta_title = models.CharField(
        max_length=255,
        blank=True,
        help_text="SEO title for search engines"
    )

    meta_description = models.TextField(
        blank=True,
        help_text="Short description for SEO"
    )

    meta_keywords = models.CharField(
        max_length=255,
        blank=True,
        help_text="Comma separated keywords"
    )
    
    
    amenities = models.ManyToManyField(
        "Amenity",
        related_name="farmhouses",
        blank=True
    )

    # ========================================================
    # PROPERTY RULES
    # ========================================================

    property_rules = models.ManyToManyField(
        "PropertyRule",
        related_name="farmhouses",
        blank=True
    )
    healthysafety = models.ManyToManyField(
        "HealthySafety",
        related_name="farmhouses",
        blank=True
    )
    
    cancellation_policy = models.ManyToManyField(
        "CancellationPolicy",
        related_name="farmhouses",
        blank=True
    )




    # ========================================================
    # GOOGLE MAP
    # ========================================================

    map_embed = models.TextField(
        blank=True,
        null=True,
        help_text="Paste Google Maps embed iframe"
    )

    # ========================================================
    # PROPERTY DETAILS
    # ========================================================

    max_guests = models.PositiveIntegerField(
        default=15
    )

    bedrooms = models.PositiveIntegerField(
        default=4
    )

    bathrooms = models.PositiveIntegerField(
        default=0
    )

    property_size = models.CharField(
        max_length=100,
        blank=True
    )

    # ========================================================
    # MAIN IMAGE
    # ========================================================

    image = models.ImageField(
        upload_to="farmhouses/",
        blank=True,
        null=True
    )

    # ========================================================
    # STATUS
    # ========================================================

    is_active = models.BooleanField(
        default=True
    )

    is_featured = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = [
            "-is_featured",
            "-created_at"
        ]

    def save(self, *args, **kwargs):

        if not self.slug:
            self.slug = slugify(self.name)

        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


# ============================================================
# FARMHOUSE GALLERY
# ============================================================

class FarmImage(models.Model):

    farmhouse = models.ForeignKey(
        Farmhouse,
        on_delete=models.CASCADE,
        related_name="images"
    )

    image = models.FileField(
        upload_to="farmhouses/gallery/"
    )

    title = models.CharField(
        max_length=150,
        blank=True
    )

    alt_text = models.CharField(
        max_length=255,
        blank=True
    )

    order = models.PositiveIntegerField(
        default=0
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = [
            "order",
            "-created_at"
        ]

    def __str__(self):
        return f"{self.farmhouse.name} - {self.title or 'Image'}"


# ============================================================
# FAQ
# ============================================================

class FAQ(models.Model):

    question = models.CharField(
        max_length=300
    )

    answer = models.TextField()

    is_active = models.BooleanField(
        default=True
    )

    order = models.PositiveIntegerField(
        default=0
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = [
            "order",
            "question",
        ]
        verbose_name = "FAQ"
        verbose_name_plural = "FAQs"

    def __str__(self):
        return self.question

# ============================================================
# FARMHOUSE AMENITIES
# ============================================================
# ============================================================
# FARMHOUSE AMENITIES
# ============================================================

# class FarmAmenity(models.Model):

#     farmhouse = models.ForeignKey(
#         Farmhouse,
#         on_delete=models.CASCADE,
#         related_name="farm_amenities",
#     )

#     name = models.CharField(
#         max_length=150
#     )

#     icon = models.CharField(
#         max_length=100,
#         default="fas fa-check"
#     )

#     description = models.CharField(
#         max_length=255,
#         blank=True
#     )

#     is_active = models.BooleanField(
#         default=True
#     )

#     order = models.PositiveIntegerField(
#         default=0
#     )

#     class Meta:
#         ordering = [
#             "order",
#             "name",
#         ]

#         constraints = [
#             models.UniqueConstraint(
#                 fields=[
#                     "farmhouse",
#                     "name",
#                 ],
#                 name="unique_farmhouse_amenity",
#             )
#         ]

#     def __str__(self):
#         return f"{self.farmhouse.name} - {self.name}"

# ============================================================
# FARMHOUSE PRICING
# ============================================================

class FarmPricing(models.Model):

    farmhouse = models.OneToOneField(
        Farmhouse,
        on_delete=models.CASCADE,
        related_name="pricing"
    )

    weekday_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("12000.00"),
        validators=[
            MinValueValidator(
                Decimal("0.00")
            )
        ]
    )

    weekend_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("18000.00"),
        validators=[
            MinValueValidator(
                Decimal("0.00")
            )
        ]
    )

    extra_guest_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("500.00"),
        validators=[
            MinValueValidator(
                Decimal("0.00")
            )
        ]
    )

    tax_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[
            MinValueValidator(
                Decimal("0.00")
            ),
            MaxValueValidator(
                Decimal("100.00")
            )
        ]
    )

    # Python weekday:
    #
    # Monday    = 0
    # Tuesday   = 1
    # Wednesday = 2
    # Thursday  = 3
    # Friday    = 4
    # Saturday  = 5
    # Sunday    = 6

    weekend_days = models.JSONField(
        default=list,
        blank=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def save(self, *args, **kwargs):

        if not self.weekend_days:
            self.weekend_days = [4, 5, 6]

        super().save(*args, **kwargs)

    def __str__(self):
        return f"Pricing - {self.farmhouse.name}"


# ============================================================
# SPECIAL OFFERS
# ============================================================

class Offer(models.Model):

    farmhouse = models.ForeignKey(
        Farmhouse,
        on_delete=models.CASCADE,
        related_name="offers"
    )

    name = models.CharField(
        max_length=150
    )

    description = models.TextField(
        blank=True
    )

    start_date = models.DateField()

    end_date = models.DateField()

    offer_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[
            MinValueValidator(
                Decimal("0.00")
            )
        ]
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = [
            "start_date"
        ]

    def clean(self):

        if self.end_date < self.start_date:
            raise ValidationError(
                "End date cannot be before start date."
            )

    def __str__(self):
        return f"{self.farmhouse.name} - {self.name}"




from django.db import models


class Feature(models.Model):
    title = models.CharField(max_length=150)

    description = models.TextField()

    icon = models.CharField(
        max_length=100,
        default="fas fa-star",
        help_text="Font Awesome class, e.g. fas fa-swimming-pool",
    )

    is_active = models.BooleanField(default=True)

    order = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Farmhouse Feature"
        verbose_name_plural = "Farmhouse Features"

    def __str__(self):
        return self.title


# ============================================================
# BLOCKED DATES
# ============================================================

# class BlockedDate(models.Model):

#     farmhouse = models.ForeignKey(
#         Farmhouse,
#         on_delete=models.CASCADE,
#         related_name="blocked_dates"
#     )

#     date = models.DateField()

#     reason = models.CharField(
#         max_length=255,
#         blank=True
#     )

#     is_active = models.BooleanField(
#         default=True
#     )

#     created_at = models.DateTimeField(
#         auto_now_add=True
#     )

#     class Meta:
#         ordering = [
#             "date"
#         ]

#         constraints = [
#             models.UniqueConstraint(
#                 fields=[
#                     "farmhouse",
#                     "date"
#                 ],
#                 name="unique_farmhouse_blocked_date"
#             )
#         ]

#     def __str__(self):
#         return f"{self.farmhouse.name} - {self.date}"



# # ============================================================
# # PAYMENT POLICY
# # ============================================================

# class PaymentPolicy(models.Model):

#     farmhouse = models.OneToOneField(
#         Farmhouse,
#         on_delete=models.CASCADE,
#         related_name="payment_policy"
#     )

#     advance_percentage = models.DecimalField(
#         max_digits=5,
#         decimal_places=2,
#         default=Decimal("30.00"),
#         validators=[
#             MinValueValidator(
#                 Decimal("0.00")
#             ),
#             MaxValueValidator(
#                 Decimal("100.00")
#             )
#         ]
#     )

#     allow_pay_at_farmhouse = models.BooleanField(
#         default=True
#     )

#     allow_partial_payment = models.BooleanField(
#         default=True
#     )

#     allow_full_payment = models.BooleanField(
#         default=True
#     )

#     description = models.TextField(
#         blank=True
#     )

#     is_active = models.BooleanField(
#         default=True
#     )

#     def __str__(self):
#         return self.farmhouse.name