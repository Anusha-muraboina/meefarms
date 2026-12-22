from django.contrib import admin
from django.utils.html import format_html

from .models import (
    Farmhouse,
    FarmImage,
    Amenity,
    FarmPricing,
    Offer,
    PropertyRule,
    HealthySafety,
    CancellationPolicy,
    Feature,
)


from django.contrib import admin
from .models import HeroSlides


@admin.register(HeroSlides)
class HeroSlideAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "title",
        "order",
        "is_active",
        "created_at",
    )

    list_editable = (
        "order",
        "is_active",
    )

    list_filter = (
        "is_active",
        "created_at",
    )

    search_fields = (
        "title",
        "alt_text",
    )

    ordering = ("order", "-created_at")

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Hero Slide Details",
            {
                "fields": (
                    "title",
                    "image",
                    "alt_text",
                )
            },
        ),
        (
            "Display Settings",
            {
                "fields": (
                    "order",
                    "is_active",
                )
            },
        ),
        (
            "Timestamps",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )

# ============================================================
# FARMHOUSE IMAGE INLINE
# ============================================================

class FarmImageInline(admin.TabularInline):
    

    model = FarmImage

    extra = 1

    fields = (
        "image",
        "image_preview",
        "title",
        "alt_text",
        "order",
        "is_active",
    )

    readonly_fields = (
        "image_preview",
    )

    ordering = (
        "order",
    )

    def image_preview(self, obj):

        if obj.image:
            return format_html(
                '<img src="{}" width="100" height="70" '
                'style="object-fit:cover;border-radius:8px;" />',
                obj.image.url,
            )

        return "No Image"

    image_preview.short_description = "Preview"


# ============================================================
# THINGS TO CARRY
# ============================================================

@admin.register(HealthySafety)
class HealthySafetyAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "icon",
        "order",
        "is_active",
    )

    list_filter = (
        "is_active",
    )

    search_fields = (
        "name",
    )

    list_editable = (
        "order",
        "is_active",
    )

    ordering = (
        "order",
        "name",
    )

    fields = (
        "name",
        "icon",
        "order",
        "is_active",
    )


# ============================================================
# AMENITY ADMIN
# ============================================================

@admin.register(Amenity)
class AmenityAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "icon_display",
        "description",
        "order",
        "is_active",
    )

    list_filter = (
        "is_active",
    )

    search_fields = (
        "name",
        "description",
    )

    list_editable = (
        "order",
        "is_active",
    )

    ordering = (
        "order",
        "name",
    )

    fields = (
        "name",
        "icon",
        "description",
        "order",
        "is_active",
    )

    def icon_display(self, obj):

        if not obj.icon:
            return "-"

        return format_html(
            '<i class="{}" style="font-size:20px;"></i>',
            obj.icon,
        )

    icon_display.short_description = "Icon"


# ============================================================
# PROPERTY RULE ADMIN
# ============================================================

@admin.register(PropertyRule)
class PropertyRuleAdmin(admin.ModelAdmin):

    list_display = (
        "title",
        "icon",
        # "description",
        "order",
        "is_active",
    )

    list_filter = (
        "is_active",
    )

    search_fields = (
        "title",
        # "description",
    )

    list_editable = (
        "order",
        "is_active",
    )

    ordering = (
        "order",
        "title",
    )

    fields = (
        "title",
        # "description",
        "icon",
        "order",
        "is_active",
    )


# ============================================================
# CANCELLATION POLICY ADMIN
# ============================================================

@admin.register(CancellationPolicy)
class CancellationPolicyAdmin(admin.ModelAdmin):

    list_display = (
        "title",
        "refund_percentage",
        "is_active",
    )

    list_filter = (
        "is_active",
    )

    search_fields = (
        "title",
        # "description",
    )

    list_editable = (
        "refund_percentage",
        "is_active",
    )

    fields = (
        "title",
        # "description",
        "refund_percentage",
        "is_active",
    )


# ============================================================
# FARMHOUSE ADMIN
# ============================================================

@admin.register(Farmhouse)
class FarmhouseAdmin(admin.ModelAdmin):

    list_display = (
        "image_preview",
        "name",
        "max_guests",
        "bedrooms",
        "bathrooms",
        "is_featured",
        "is_active",
        "created_at",
    )

    list_display_links = (
        "name",
    )

    list_filter = (
        "is_active",
        "is_featured",
        "amenities",
        "property_rules",
        "healthysafety",
        "cancellation_policy",
    )

    search_fields = (
        "name",
        "address",
        "location",
        "slug",
    )

    prepopulated_fields = {
        "slug": ("name",),
    }

    filter_horizontal = (
        "amenities",
        "property_rules",
        "healthysafety",
        "cancellation_policy",
    )

    readonly_fields = (
        "image_preview",
        "created_at",
        "updated_at",
    )

    fieldsets = (

        # ====================================================
        # BASIC
        # ====================================================

        (
            "Basic Information",
            {
                "fields": (
                    "name",
                    "slug",
                    "short_description",
                    "description",
                    "check_in_time",
                    "check_out_time",
                )
            }
        ),

        # ====================================================
        # LOCATION
        # ====================================================

        (
            "Location",
            {
                "fields": (
                    "location",
                    "address",
                    "map_embed",
                )
            }
        ),

        # ====================================================
        # PROPERTY DETAILS
        # ====================================================

        (
            "Property Details",
            {
                "fields": (
                    "max_guests",
                    "bedrooms",
                    "bathrooms",
                    "property_size",
                )
            }
        ),

        # ====================================================
        # AMENITIES
        # ====================================================

        (
            "Amenities",
            {
                "fields": (
                    "amenities",
                )
            }
        ),

        # ====================================================
        # PROPERTY RULES
        # ====================================================

        (
            "Property Rules",
            {
                "fields": (
                    "property_rules",
                )
            }
        ),

        # ====================================================
        # THINGS TO CARRY
        # ====================================================

        (
            "Things To Carry",
            {
                "fields": (
                    "healthysafety",
                )
            }
        ),

        # ====================================================
        # CANCELLATION POLICY
        # ====================================================

        (
            "Cancellation Policy",
            {
                "fields": (
                    "cancellation_policy",
                )
            }
        ),

        # ====================================================
        # MAIN IMAGE
        # ====================================================

        (
            "Main Image",
            {
                "fields": (
                    "image",
                    "image_preview",
                )
            }
        ),

        # ====================================================
        # SEO
        # ====================================================

        (
            "SEO",
            {
                "classes": (
                    "collapse",
                ),
                "fields": (
                    "meta_title",
                    "meta_description",
                    "meta_keywords",
                )
            }
        ),

        # ====================================================
        # STATUS
        # ====================================================

        (
            "Status",
            {
                "fields": (
                    "is_active",
                    "is_featured",
                )
            }
        ),

        # ====================================================
        # SYSTEM
        # ====================================================

        (
            "System Information",
            {
                "classes": (
                    "collapse",
                ),
                "fields": (
                    "created_at",
                    "updated_at",
                )
            }
        ),
    )

    inlines = (
        FarmImageInline,
    )

    ordering = (
        "-is_featured",
        "-created_at",
    )

    def image_preview(self, obj):

        if obj.image:

            return format_html(
                '<img src="{}" width="120" height="80" '
                'style="object-fit:cover;border-radius:10px;" />',
                obj.image.url,
            )

        return "No Image"

    image_preview.short_description = "Image"


# ============================================================
# FARM PRICING ADMIN
# ============================================================

@admin.register(FarmPricing)
class FarmPricingAdmin(admin.ModelAdmin):

    list_display = (
        "farmhouse",
        "weekday_price",
        "weekend_price",
        "extra_guest_price",
        "tax_rate",
        "weekend_days_display",
        "updated_at",
    )

    list_filter = (
        "updated_at",
    )

    search_fields = (
        "farmhouse__name",
    )

    autocomplete_fields = (
        "farmhouse",
    )

    readonly_fields = (
        "updated_at",
    )

    fieldsets = (

        (
            "Farmhouse",
            {
                "fields": (
                    "farmhouse",
                )
            }
        ),

        (
            "Pricing",
            {
                "fields": (
                    "weekday_price",
                    "weekend_price",
                    "extra_guest_price",
                    "tax_rate",
                )
            }
        ),

        (
            "Weekend Configuration",
            {
                "fields": (
                    "weekend_days",
                ),
                "description": (
                    "Python weekday numbers: "
                    "Monday=0, Tuesday=1, Wednesday=2, "
                    "Thursday=3, Friday=4, Saturday=5, Sunday=6."
                ),
            }
        ),

        (
            "System",
            {
                "classes": (
                    "collapse",
                ),
                "fields": (
                    "updated_at",
                )
            }
        ),
    )

    def weekend_days_display(self, obj):

        if not obj.weekend_days:
            return "-"

        days = {
            0: "Mon",
            1: "Tue",
            2: "Wed",
            3: "Thu",
            4: "Fri",
            5: "Sat",
            6: "Sun",
        }

        return ", ".join(
            days.get(day, str(day))
            for day in obj.weekend_days
        )

    weekend_days_display.short_description = "Weekend"


# ============================================================
# OFFER ADMIN
# ============================================================

@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "farmhouse",
        "offer_price",
        "start_date",
        "end_date",
        "is_active",
        "created_at",
    )

    list_filter = (
        "is_active",
        "start_date",
        "end_date",
    )

    search_fields = (
        "name",
        "description",
        "farmhouse__name",
    )

    autocomplete_fields = (
        "farmhouse",
    )

    readonly_fields = (
        "created_at",
    )

    fieldsets = (

        (
            "Offer Details",
            {
                "fields": (
                    "farmhouse",
                    "name",
                    "description",
                    "offer_price",
                )
            }
        ),

        (
            "Offer Period",
            {
                "fields": (
                    "start_date",
                    "end_date",
                )
            }
        ),

        (
            "Status",
            {
                "fields": (
                    "is_active",
                )
            }
        ),

        (
            "System",
            {
                "classes": (
                    "collapse",
                ),
                "fields": (
                    "created_at",
                )
            }
        ),
    )

    ordering = (
        "start_date",
    )
    
    
from django.contrib import admin

from .models import FAQ


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):

    list_display = (
        "question",
        "is_active",
        "order",
        "created_at",
        "updated_at",
    )

    list_filter = (
        "is_active",
        "created_at",
    )

    search_fields = (
        "question",
        "answer",
    )

    list_editable = (
        "is_active",
        "order",
    )

    ordering = (
        "order",
        "question",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "FAQ Details",
            {
                "fields": (
                    "question",
                    "answer",
                )
            },
        ),
        (
            "Display Settings",
            {
                "fields": (
                    "is_active",
                    "order",
                )
            },
        ),
        (
            "Timestamps",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                ),
                "classes": (
                    "collapse",
                ),
            },
        ),
    )
    
    
admin.site.register(Feature)