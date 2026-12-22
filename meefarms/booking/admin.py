from django.contrib import admin

# Register your models here.
# bookings/admin.py

from django.contrib import admin
from django.utils.html import format_html

from .models import (
    Booking,
    BlockedDate,
    FarmhousePaymentPolicy,
    Invoice,
    CancelReason,
    OrderCancelComment,
)


from decimal import Decimal

# ============================================================
# BOOKING ADMIN
# ============================================================

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):

    list_display = (
        "booking_id",
        # "guest_info",
        "farmhouse",
        "booking_dates",
        "total_amount_display",
        "payment_display",
        "status_badge",
        "created_at",
        "actual_payment_method",
    )

    list_filter = (
        "status",
        "payment_status",
        "payment_method",
        "farmhouse",
        "created_at",
    )

    search_fields = (
        "booking_id",
        # "guest_name",
        # "guest_email",
        # "guest_phone",
        "transaction_id",
        "payment_id",
    )

    readonly_fields = (
        "booking_id",
        "created_at",
        "confirmation_email_sent_at",
        "cancelled_at",
        "advance_paid_display",
        "remaining_display",
        "nights_display",
        "actual_payment_method",
    )

    ordering = ("-created_at",)

    list_per_page = 25

    fieldsets = (

        # ----------------------------------------------------
        # BOOKING
        # ----------------------------------------------------

        (
            "Booking Information",
            {
                "fields": (
                    "booking_id",
                    "farmhouse",
                    "user",

                    # "guest_name",
                    # "guest_email",
                    # "guest_phone",

                    "check_in",
                    "check_out",
                    "check_in_time",

                    # "guest_count",
                    # "extra_guest_count",

                    "address",
                    "special_requests",
                    
                    "actual_payment_method",
                )
            },
        ),

        # ----------------------------------------------------
        # PRICE
        # ----------------------------------------------------

        (
            "Pricing",
            {
                "fields": (
                    "sub_total",
                    "disc_price",
                    "tax_price",
                    "total_amount",

                    "admin_discount",
                    "admin_amount",

                    "advance_amount",
                    "remaining_amount",

                    "advance_paid_display",
                    "remaining_display",
                    "nights_display",
                )
            },
        ),

        # ----------------------------------------------------
        # PAYMENT
        # ----------------------------------------------------

        (
            "Payment",
            {
                "fields": (
                    "payment_method",
                    "payment_status",
                    "transaction_id",
                    "payment_id",
                )
            },
        ),

        # ----------------------------------------------------
        # STATUS
        # ----------------------------------------------------

        (
            "Booking Status",
            {
                "fields": (
                    "status",
                    "cancelled_by",
                    "cancelled_at",
                    "confirmation_email_sent_at",
                )
            },
        ),

        # ----------------------------------------------------
        # SYSTEM
        # ----------------------------------------------------

        (
            "System Information",
            {
                "classes": ("collapse",),
                "fields": (
                    "created_at",
                )
            },
        ),
    )

    # ========================================================
    # DISPLAY
    # ========================================================

    # @admin.display(description="Guest")
    # def guest_info(self, obj):

    #     return format_html(
    #         "<strong>{}</strong><br>"
    #         "<small>{}</small><br>"
    #         "<small>{}</small>",
    #         obj.guest_name,
    #         obj.guest_email,
    #         obj.guest_phone,
    #     )

    @admin.display(description="Stay")
    def booking_dates(self, obj):

        return format_html(
            "{} → {}<br>"
            "<small>{} night(s)</small>",
            obj.check_in,
            obj.check_out,
            obj.nights,
        )

    # @admin.display(description="Total")
    # def total_amount_display(self, obj):

    #     return format_html(
    #         "<strong>₹{:,.2f}</strong>",
    #         obj.total_amount,
    #     )
    
    @admin.display(description="Total")
    def total_amount_display(self, obj):

        amount = Decimal(str(obj.total_amount or "0"))

        amount_text = f"₹{amount:,.2f}"

        return format_html(
            "<strong>{}</strong>",
            amount_text,
        )


    # @admin.display(description="Payment")
    # def payment_display(self, obj):

    #     paid = obj.advance_paid
    #     remaining = obj.get_remaining_amount()

    #     return format_html(
    #         "<strong>₹{:,.2f}</strong><br>"
    #         "<small>Paid: ₹{:,.2f}</small><br>"
    #         "<small>Due: ₹{:,.2f}</small>",
    #         obj.total_amount,
    #         paid,
    #         remaining,
    #     )
    
    def payment_display(self, obj):

        total = Decimal(
            str(obj.total_amount or "0")
        )
        paid = Decimal(
            str(obj.advance_paid or "0")
        )
        remaining = Decimal(
            str(obj.get_remaining_amount() or "0")
        )
        total_text = f"₹{total:,.2f}"
        paid_text = f"₹{paid:,.2f}"
        remaining_text = f"₹{remaining:,.2f}"
        return format_html(
            "<strong>{}</strong><br>"
            "<small>Paid: {}</small><br>"
            "<small>Due: {}</small>",
            total_text,
            paid_text,
            remaining_text,
        )
    @admin.display(description="Status")
    def status_badge(self, obj):

        colors = {
            "pending": "#f59e0b",
            "confirmed": "#16a34a",
            "cancelled": "#dc2626",
            "completed": "#2563eb",
        }
        color = colors.get(
            obj.status,
            "#6b7280",
        )
        return format_html(
            '<span style="'
            'background:{};'
            'color:#fff;'
            'padding:5px 10px;'
            'border-radius:20px;'
            'font-size:12px;'
            'font-weight:600;'
            'display:inline-block;'
            '">'
            '{}'
            '</span>',
            color,
            obj.get_status_display(),
        )

    # @admin.display(
    #     description="Advance Paid"
    # )
    # def advance_paid_display(self, obj):

    #     return f"₹{obj.advance_paid:,.2f}"
    
    @admin.display(description="Advance Paid")
    def advance_paid_display(self, obj):
        amount = Decimal(str(obj.advance_paid or 0))
        return f"₹{amount:,.2f}"

    # @admin.display(
    #     description="Remaining Amount"
    # )
    # def remaining_display(self, obj):

    #     return f"₹{obj.get_remaining_amount():,.2f}"
    
    
    @admin.display(description="Remaining Amount")
    def remaining_display(self, obj):
        amount = Decimal(str(obj.get_remaining_amount() or 0))
        return f"₹{amount:,.2f}"

    @admin.display(
        description="Nights"
    )
    def nights_display(self, obj):

        return obj.nights

    # ========================================================
    # ACTIONS
    # ========================================================

    actions = (
        "confirm_bookings",
        "mark_completed",
        "cancel_bookings",
        "mark_payment_paid",
        "mark_payment_pending",
    )

    @admin.action(
        description="Confirm selected bookings"
    )
    def confirm_bookings(self, request, queryset):

        updated = queryset.exclude(
            status="cancelled"
        ).update(
            status="confirmed"
        )

        self.message_user(
            request,
            f"{updated} booking(s) confirmed.",
        )

    @admin.action(
        description="Mark selected bookings completed"
    )
    def mark_completed(self, request, queryset):

        updated = queryset.filter(
            status="confirmed"
        ).update(
            status="completed"
        )

        self.message_user(
            request,
            f"{updated} booking(s) completed.",
        )

    @admin.action(
        description="Cancel selected bookings"
    )
    def cancel_bookings(self, request, queryset):

        updated = queryset.exclude(
            status="completed"
        ).update(
            status="cancelled",
            cancelled_by="admin",
        )

        self.message_user(
            request,
            f"{updated} booking(s) cancelled.",
        )

    @admin.action(
        description="Mark payment as paid"
    )
    def mark_payment_paid(self, request, queryset):

        updated = queryset.update(
            payment_status="paid"
        )

        self.message_user(
            request,
            f"{updated} booking(s) marked as paid.",
        )

    @admin.action(
        description="Mark payment as pending"
    )
    def mark_payment_pending(self, request, queryset):

        updated = queryset.update(
            payment_status="pending"
        )

        self.message_user(
            request,
            f"{updated} booking(s) marked as pending.",
        )


# ============================================================
# BLOCKED DATES
# ============================================================

@admin.register(BlockedDate)
class BlockedDateAdmin(admin.ModelAdmin):

    list_display = (
        "farmhouse",
        "start_date",
        "end_date",
        "reason",
        "created_at",
    )

    list_filter = (
        "farmhouse",
        "start_date",
        "end_date",
    )

    search_fields = (
        "farmhouse__name",
        "reason",
    )

    readonly_fields = (
        "created_at",
    )

    ordering = (
        "-start_date",
    )


# ============================================================
# FARMHOUSE PAYMENT POLICY
# ============================================================

@admin.register(FarmhousePaymentPolicy)
class FarmhousePaymentPolicyAdmin(admin.ModelAdmin):

    list_display = (
        "farmhouse",
        "pay_at_farmhouse",
        "partial_payment",
        "full_payment",
    )

    list_filter = (
        "allow_pay_at_farmhouse",
        "allow_partial_payment",
        "allow_full_payment",
    )

    search_fields = (
        "farmhouse__name",
    )

    @admin.display(
        description="Pay at Farmhouse"
    )
    def pay_at_farmhouse(self, obj):

        return "✓" if obj.allow_pay_at_farmhouse else "✕"

    @admin.display(
        description="Partial Payment"
    )
    def partial_payment(self, obj):

        return "✓" if obj.allow_partial_payment else "✕"

    @admin.display(
        description="Full Payment"
    )
    def full_payment(self, obj):

        return "✓" if obj.allow_full_payment else "✕"


# ============================================================
# INVOICE
# ============================================================

@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):

    list_display = (
        "invoice_id",
        "booking_id",
        "user",
        "invoice_date",
        "is_active",
    )

    list_filter = (
        "is_active",
        "invoice_date",
    )

    search_fields = (
        "invoice_id",
        "booking__booking_id",
        # "booking__guest_name",
        # "booking__guest_email",
    )

    readonly_fields = (
        "invoice_id",
        "invoice_date",
    )

    ordering = (
        "-invoice_date",
    )

    @admin.display(
        description="Booking"
    )
    def booking_id(self, obj):

        return obj.booking.booking_id


# ============================================================
# CANCEL REASON
# ============================================================

@admin.register(CancelReason)
class CancelReasonAdmin(admin.ModelAdmin):

    list_display = (
        "reason",
        "is_active",
    )

    list_filter = (
        "is_active",
    )

    search_fields = (
        "reason",
    )

    list_editable = (
        "is_active",
    )


# ============================================================
# CANCELLATION COMMENTS
# ============================================================

@admin.register(OrderCancelComment)
class OrderCancelCommentAdmin(admin.ModelAdmin):

    list_display = (
        "booking",
        "user",
        "reason",
        "short_comment",
        "timestamp",
    )

    list_filter = (
        "reason",
        "timestamp",
    )

    search_fields = (
        "booking__booking_id",
        # "booking__guest_name",
        "user__email",
        "comment",
    )

    readonly_fields = (
        "timestamp",
    )

    ordering = (
        "-timestamp",
    )

    @admin.display(
        description="Comment"
    )
    def short_comment(self, obj):

        if not obj.comment:
            return "-"

        if len(obj.comment) > 60:
            return obj.comment[:60] + "..."

        return obj.comment