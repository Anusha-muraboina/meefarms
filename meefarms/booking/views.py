from decimal import Decimal
from datetime import timedelta

import razorpay

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework import status
from rest_framework.generics import ListAPIView, RetrieveAPIView

from farmhouse.models import Farmhouse
from coupon.models import Coupon

from .models import (
    Booking,
    BlockedDate,
    Invoice
)

from .serializers import (
    BookingCreateSerializer,
    BookingSerializer,
)


# ============================================================
# RAZORPAY CLIENT
# ============================================================

razorpay_client = razorpay.Client(
    auth=(
        settings.RAZORPAY_KEY_ID,
        settings.RAZORPAY_KEY_SECRET,
    )
)


from datetime import timedelta


def validate_coupon_for_booking(coupon, check_in, check_out):

    # 1. Check whether coupon is active
    if not coupon.is_active:
        raise ValueError("This coupon is inactive.")

    # 2. Check selected booking dates
    # Coupon end_date is inclusive.
    # Checkout is exclusive in normal hotel booking logic.
    last_valid_checkout = coupon.end_date + timedelta(days=1)

    if check_in < coupon.start_date:
        raise ValueError(
            f"This coupon is valid from "
            f"{coupon.start_date.strftime('%d %b %Y')}."
        )

    if check_out > last_valid_checkout:
        raise ValueError(
            f"This coupon is valid only for bookings "
            f"within {coupon.start_date.strftime('%d %b %Y')} "
            f"to {coupon.end_date.strftime('%d %b %Y')}."
        )

    # 3. Check usage limit
    if (
        coupon.usage_limit > 0
        and coupon.total_usage >= coupon.usage_limit
    ):
        raise ValueError(
            "This coupon usage limit has been reached."
        )

    return True

# ============================================================
# HELPER - CALCULATE BOOKING PRICE
# ============================================================

def calculate_booking_price(
    farmhouse,
    check_in,
    check_out,
    extra_guest_count,
    coupon_code=""
):

    pricing = getattr(
        farmhouse,
        "pricing",
        None
    )

    if not pricing:
        raise ValueError(
            "Pricing is not configured for this farmhouse."
        )

    weekday_price = Decimal(
        pricing.weekday_price or 0
    )

    weekend_price = Decimal(
        pricing.weekend_price or 0
    )

    extra_guest_price = Decimal(
        pricing.extra_guest_price or 0
    )

    weekend_days = (
        pricing.weekend_days
        or []
    )

    subtotal = Decimal("0.00")

    current_date = check_in

    nights = 0

    daily_prices = []

    # ========================================================
    # DAILY PRICE
    # ========================================================

    while current_date < check_out:

        if current_date.weekday() in weekend_days:

            nightly_price = weekend_price

            price_type = "weekend"

        else:

            nightly_price = weekday_price

            price_type = "weekday"

        subtotal += nightly_price

        if extra_guest_count > 0:

            subtotal += (
                extra_guest_price *
                extra_guest_count
            )

        daily_prices.append({
            "date": current_date.isoformat(),
            "price": str(nightly_price),
            "type": price_type,
        })

        nights += 1

        current_date += timedelta(days=1)

    subtotal = subtotal.quantize(
        Decimal("0.01")
    )

    # ========================================================
    # COUPON
    # ========================================================

    # ========================================================
    # COUPON
    # ========================================================

    discount = Decimal("0.00")

    coupon = None

    if coupon_code:

        coupon_code = coupon_code.strip().upper()

        try:

            coupon = Coupon.objects.get(
                code__iexact=coupon_code
            )

        except Coupon.DoesNotExist:

            raise ValueError(
                "Invalid coupon code."
            )


        # ----------------------------------------------------
        # ACTIVE / DATE / USAGE
        # ----------------------------------------------------

        # if not coupon.is_valid():

        #     raise ValueError(
        #         "Coupon is expired, inactive, or usage limit reached."
        #     )
        
        
        validate_coupon_for_booking(
            coupon=coupon,
            check_in=check_in,
            check_out=check_out
        )


        # ----------------------------------------------------
        # FARMHOUSE
        # ----------------------------------------------------

        if (
            coupon.farmhouse_id is not None
            and coupon.farmhouse_id != farmhouse.id
        ):

            raise ValueError(
                "This coupon is not valid for this farmhouse."
            )


        # ----------------------------------------------------
        # CALCULATE DISCOUNT
        # ----------------------------------------------------

        discount = coupon.calculate_discount(
            subtotal
        )


        # ----------------------------------------------------
        # MINIMUM BOOKING AMOUNT
        # ----------------------------------------------------

        if (
            subtotal <
            coupon.min_booking_amount
        ):

            raise ValueError(
                f"Minimum booking amount is "
                f"₹{coupon.min_booking_amount:,.2f}."
            )


        discount = Decimal(
            discount
        ).quantize(
            Decimal("0.01")
        )

    # ========================================================
    # TAX
    # ========================================================

    tax_rate = Decimal(
        pricing.tax_rate or 0
    )

    taxable_amount = (
        subtotal - discount
    ).quantize(
        Decimal("0.01")
    )

    tax_price = (
        taxable_amount *
        tax_rate /
        Decimal("100")
    ).quantize(
        Decimal("0.01")
    )

    # ========================================================
    # TOTAL
    # ========================================================

    total_amount = (
        taxable_amount +
        tax_price
    ).quantize(
        Decimal("0.01")
    )

    return {
        "pricing": pricing,
        "nights": nights,
        "subtotal": subtotal,
        "discount": discount,
        "tax_price": tax_price,
        "total_amount": total_amount,
        "daily_prices": daily_prices,
        "coupon": coupon,
        
    }


# ============================================================
# CREATE BOOKING
# ============================================================

class BookingCreateAPIView(APIView):

    # authentication_classes = []
    permission_classes = [IsAuthenticated]

    # permission_classes = [AllowAny]

    def post(self, request):


        print("Authenticated:", request.user.is_authenticated)
        print("User ID:", request.user.id)
        print("Username:", request.user.username)
        print("Email:", request.user.email)
        
        serializer = BookingCreateSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        data = serializer.validated_data

        farmhouse = data["farmhouse"]

        check_in = data["check_in"]

        check_out = data["check_out"]

        extra_guest_count = data.get(
            "extra_guest_count",
            0
        )

        payment_method = data[
            "payment_method"
        ]

        coupon_code = (
            data.get("coupon_code") or ""
        ).strip()

        special_requests = (
            data.get("special_requests") or ""
        ).strip()

        # ====================================================
        # FARMHOUSE
        # ====================================================

        if not farmhouse.is_active:

            return Response(
                {
                    "success": False,
                    "message":
                        "Farmhouse is not available."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ====================================================
        # EXTRA GUEST VALIDATION
        # ====================================================

        if extra_guest_count < 0:

            extra_guest_count = 0

        if extra_guest_count > 5:

            return Response(
                {
                    "success": False,
                    "message":
                        "Maximum 5 extra guests are allowed."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ====================================================
        # DATE VALIDATION
        # ====================================================

        today = timezone.localdate()

        if check_in < today:

            return Response(
                {
                    "success": False,
                    "message":
                        "Check-in cannot be in the past."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if check_out <= check_in:

            return Response(
                {
                    "success": False,
                    "message":
                        "Check-out must be after check-in."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        nights = (
            check_out - check_in
        ).days

        if nights <= 0:

            return Response(
                {
                    "success": False,
                    "message":
                        "At least one night is required."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ====================================================
        # MANUAL BLOCKED DATES
        #
        # These always block the selected dates.
        # ====================================================

        blocked = BlockedDate.objects.filter(
            farmhouse=farmhouse,

            start_date__lt=check_out,

            end_date__gt=check_in,
        ).exists()

        if blocked:

            return Response(
                {
                    "success": False,
                    "message":
                        "Selected dates are blocked."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ====================================================
        # EXISTING CONFIRMED BOOKING
        #
        # IMPORTANT:
        #
        # ONLY CONFIRMED BOOKINGS BLOCK DATES.
        #
        # Pending Pay-at-Farmhouse bookings DO NOT block.
        # ====================================================

        existing_booking = Booking.objects.filter(

            farmhouse=farmhouse,

            status="confirmed",

            check_in__lt=check_out,

            check_out__gt=check_in,

        ).exists()

        if existing_booking:

            return Response(
                {
                    "success": False,
                    "message":
                        "Farmhouse is already booked for these dates."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ====================================================
        # PAYMENT POLICY
        # ====================================================

        payment_policy = getattr(
            farmhouse,
            "payment_policy",
            None
        )

        # ----------------------------------------------------
        # PAY AT FARMHOUSE
        # ----------------------------------------------------

        if payment_method == "farmhouse":

            if (
                payment_policy
                and not payment_policy.allow_pay_at_farmhouse
            ):

                return Response(
                    {
                        "success": False,
                        "message":
                            "Pay at farmhouse is not available."
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

        # ----------------------------------------------------
        # 30% PAYMENT
        # ----------------------------------------------------

        elif payment_method == "partial_razorpay":

            if (
                payment_policy
                and not payment_policy.allow_partial_payment
            ):

                return Response(
                    {
                        "success": False,
                        "message":
                            "Partial payment is not available."
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

        # ----------------------------------------------------
        # FULL PAYMENT
        # ----------------------------------------------------

        elif payment_method == "full_razorpay":

            if (
                payment_policy
                and not payment_policy.allow_full_payment
            ):

                return Response(
                    {
                        "success": False,
                        "message":
                            "Full payment is not available."
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

        # ----------------------------------------------------
        # INVALID PAYMENT METHOD
        # ----------------------------------------------------

        else:

            return Response(
                {
                    "success": False,
                    "message":
                        "Invalid payment method."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ====================================================
        # CALCULATE PRICE
        # ====================================================

        try:

            pricing_data = calculate_booking_price(

                farmhouse=farmhouse,

                check_in=check_in,

                check_out=check_out,

                extra_guest_count=extra_guest_count,

                coupon_code=coupon_code,
            )

        except ValueError as e:

            return Response(
                {
                    "success": False,
                    "message": str(e),
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        except Exception as e:

            return Response(
                {
                    "success": False,
                    "message":
                        "Unable to calculate booking price.",

                    "error": str(e),
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        subtotal = pricing_data[
            "subtotal"
        ]

        discount = pricing_data[
            "discount"
        ]

        tax_price = pricing_data[
            "tax_price"
        ]

        total_amount = pricing_data[
            "total_amount"
        ]

        # ====================================================
        # PAYMENT CALCULATION
        # ====================================================

        if payment_method == "farmhouse":

            # No online payment.

            advance_amount = Decimal(
                "0.00"
            )

            remaining_amount = (
                total_amount
            )

        elif payment_method == "partial_razorpay":

            # 30% payment.

            advance_amount = (
                total_amount *
                Decimal("0.30")
            ).quantize(
                Decimal("0.01")
            )

            remaining_amount = (
                total_amount -
                advance_amount
            ).quantize(
                Decimal("0.01")
            )

        elif payment_method == "full_razorpay":

            # 100% payment.

            advance_amount = (
                total_amount
            ).quantize(
                Decimal("0.01")
            )

            remaining_amount = Decimal(
                "0.00"
            )

        # ====================================================
        # CREATE BOOKING
        #
        # IMPORTANT:
        #
        # EVERY NEW BOOKING STARTS AS PENDING.
        #
        # Pay at Farmhouse:
        #       pending -> stays pending
        #
        # Razorpay:
        #       pending -> confirmed ONLY after
        #       successful payment verification.
        # ====================================================

        try:

            with transaction.atomic():

                booking = Booking.objects.create(
                    
                    user=request.user,  

                    # user=(
                    #     request.user
                    #     if request.user.is_authenticated
                    #     else None
                    # ),

                    farmhouse=farmhouse,

                    check_in=check_in,

                    check_out=check_out,

                    special_requests=special_requests,

                    sub_total=subtotal,

                    disc_price=discount,

                    tax_price=tax_price,

                    total_amount=total_amount,

                    remaining_amount=remaining_amount,

                    advance_amount=advance_amount,

                    payment_method=payment_method,

                    payment_status="pending",

                    status="pending",
                )

        except Exception as e:

            return Response(
                {
                    "success": False,
                    "message":
                        "Unable to create booking.",

                    "error": str(e),
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        # ====================================================
        # RESPONSE
        # ====================================================

        return Response(
            {
                "success": True,

                "message":
                    "Booking created successfully.",

                "data": {

                    "booking_id":
                        booking.booking_id,

                    "farmhouse_id":
                        farmhouse.id,

                    "farmhouse_name":
                        farmhouse.name,

                    "user_id": (
                        request.user.id
                        if request.user.is_authenticated
                        else None
                    ),

                    "user_name": (
                        request.user.get_full_name()
                        if request.user.is_authenticated
                        else ""
                    ),

                    "user_email": (
                        request.user.email
                        if request.user.is_authenticated
                        else ""
                    ),

                    "check_in":
                        booking.check_in.isoformat(),

                    "check_out":
                        booking.check_out.isoformat(),

                    "nights":
                        nights,

                    "extra_guest_count":
                        extra_guest_count,

                    "subtotal":
                        str(subtotal),

                    "discount":
                        str(discount),

                    "tax":
                        str(tax_price),

                    "total_amount":
                        str(total_amount),

                    "advance_amount":
                        str(advance_amount),

                    "remaining_amount":
                        str(remaining_amount),

                    "payment_method":
                        booking.payment_method,

                    "payment_status":
                        booking.payment_status,

                    "status":
                        booking.status,
                }
            },

            status=status.HTTP_201_CREATED
        )





# ============================================================
# BLOCKED DATES API
# ============================================================

# class BlockedDatesAPIView(APIView):

#     permission_classes = [AllowAny]
#     authentication_classes = []

#     def get(self, request, farmhouse_id):

#         # ====================================================
#         # CONFIRMED BOOKINGS ONLY
#         # ====================================================

#         bookings = Booking.objects.filter(
#             farmhouse_id=farmhouse_id,
#             status="confirmed",
#         ).only(
#             "check_in",
#             "check_out",
#         )

#         blocked_dates = []

#         for booking in bookings:

#             current_date = booking.check_in

#             # Example:
#             #
#             # check_in  = 14
#             # check_out = 15
#             #
#             # blocked = 14
#             # checkout date 15 remains available

#             while current_date < booking.check_out:

#                 blocked_dates.append(
#                     current_date.isoformat()
#                 )

#                 current_date += timedelta(days=1)

#         # Remove duplicates
#         blocked_dates = sorted(
#             set(blocked_dates)
#         )

#         return Response(
#             {
#                 "success": True,

#                 "farmhouse_id":
#                     farmhouse_id,

#                 "blocked_dates":
#                     blocked_dates,
#             },
#             status=status.HTTP_200_OK
#         )
        
     
     


from datetime import timedelta

from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status

from .models import Booking




from datetime import timedelta
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status

from .models import Booking, BlockedDate


class BlockedDatesAPIView(APIView):

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, farmhouse_id):

        # ==========================================
        # 1. ADMIN BLOCKED DATES
        # ==========================================

        manual_blocks = BlockedDate.objects.filter(
            farmhouse_id=farmhouse_id
        ).values(
            "start_date",
            "end_date",
            "reason"
        )

        blocked_dates = set()
        blocked_ranges = []

        for block in manual_blocks:

            start_date = block["start_date"]
            end_date = block["end_date"]

            blocked_ranges.append({
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "reason": block["reason"],
                "type": "manual",
                "label": "Blocked by Admin"
            })

            # End date is EXCLUSIVE
            current_date = start_date

            while current_date < end_date:

                blocked_dates.add(
                    current_date.isoformat()
                )

                current_date += timedelta(days=1)

        # ==========================================
        # 2. USER CONFIRMED BOOKINGS
        # ==========================================

        bookings = Booking.objects.filter(
            farmhouse_id=farmhouse_id,
            status="confirmed"
        ).only(
            "check_in",
            "check_out"
        )

        booking_ranges = []
        booked_dates = set()

        for booking in bookings:

            check_in = booking.check_in
            check_out = booking.check_out

            booking_ranges.append({
                "start_date": check_in.isoformat(),
                "end_date": check_out.isoformat(),
                "type": "booking",
                "label": "Booked by User"
            })

            # Checkout date is EXCLUSIVE
            current_date = check_in

            while current_date < check_out:

                booked_dates.add(
                    current_date.isoformat()
                )

                current_date += timedelta(days=1)

        # ==========================================
        # 3. RESPONSE
        # ==========================================

        return Response({

            "success": True,

            "farmhouse_id": farmhouse_id,

            # All unavailable dates (for calendar disabling)
            "blocked_dates": sorted(
                blocked_dates | booked_dates
            ),

            # Admin blocked dates only
            "blocked_ranges": blocked_ranges,    

            # Confirmed user bookings only
            "booking_ranges": booking_ranges,

            # User booked dates only
            "booked_dates": sorted(booked_dates),
            
            "admin_blocked_dates": sorted(blocked_dates),

        }, status=status.HTTP_200_OK)
        
        
        
        
# class BlockedDatesAPIView(APIView):

#     permission_classes = [AllowAny]
#     authentication_classes = []

#     def get(self, request, farmhouse_id):

#         bookings = (
#             Booking.objects
#             .filter(
#                 farmhouse_id=farmhouse_id,
#                 status="confirmed",
#             )
#             .only(
#                 "check_in",
#                 "check_out",
#             )
#         )

#         blocked_dates = set()
#         booking_ranges = []

#         for booking in bookings:

#             check_in = booking.check_in
#             check_out = booking.check_out

#             # Store the booking range
#             booking_ranges.append({
#                 "check_in": check_in.isoformat(),
#                 "check_out": check_out.isoformat(),
#             })

#             # Occupied nights
#             current_date = check_in

#             while current_date < check_out:

#                 blocked_dates.add(
#                     current_date.isoformat()
#                 )

#                 current_date += timedelta(days=1)

#         return Response(
#             {
#                 "success": True,

#                 "farmhouse_id": farmhouse_id,

#                 "blocked_dates": sorted(
#                     blocked_dates
#                 ),

#                 "booking_ranges": booking_ranges,
#             },
#             status=status.HTTP_200_OK,
#         )


   
        
import json
import hmac
import hashlib

from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from rest_framework.views import APIView
from rest_framework.permissions import AllowAny

from .models import Booking


@csrf_exempt
class RazorpayWebhookAPIView(APIView):
    """
    Razorpay Webhook

    Handles:
    - payment.captured
    - order.paid

    URL:
        /booking/payments/webhook/
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request, *args, **kwargs):

        # ---------------------------------------------------------
        # 1. Get Razorpay signature
        # ---------------------------------------------------------
        webhook_signature = request.headers.get(
            "X-Razorpay-Signature"
        )

        if not webhook_signature:
            return JsonResponse(
                {
                    "success": False,
                    "message": "Missing Razorpay webhook signature"
                },
                status=400
            )

        # ---------------------------------------------------------
        # 2. Get raw request body
        # IMPORTANT:
        # Signature must be calculated using RAW body
        # ---------------------------------------------------------
        raw_body = request.body

        # ---------------------------------------------------------
        # 3. Get webhook secret
        # ---------------------------------------------------------
        webhook_secret = getattr(
            settings,
            "RAZORPAY_WEBHOOK_SECRET",
            None
        )

        if not webhook_secret:
            return JsonResponse(
                {
                    "success": False,
                    "message": "RAZORPAY_WEBHOOK_SECRET is not configured"
                },
                status=500
            )

        # ---------------------------------------------------------
        # 4. Generate expected signature
        # ---------------------------------------------------------
        generated_signature = hmac.new(
            webhook_secret.encode("utf-8"),
            raw_body,
            hashlib.sha256
        ).hexdigest()

        # ---------------------------------------------------------
        # 5. Compare signatures securely
        # ---------------------------------------------------------
        if not hmac.compare_digest(
            generated_signature,
            webhook_signature
        ):
            return JsonResponse(
                {
                    "success": False,
                    "message": "Invalid Razorpay webhook signature"
                },
                status=400
            )

        # ---------------------------------------------------------
        # 6. Parse JSON
        # ---------------------------------------------------------
        try:
            payload = json.loads(raw_body.decode("utf-8"))

        except json.JSONDecodeError:
            return JsonResponse(
                {
                    "success": False,
                    "message": "Invalid JSON payload"
                },
                status=400
            )

        # ---------------------------------------------------------
        # 7. Get event
        # ---------------------------------------------------------
        event = payload.get("event")

        # ---------------------------------------------------------
        # 8. We only need successful payment events
        # ---------------------------------------------------------
        if event not in [
            "payment.captured",
            "order.paid",
        ]:
            return JsonResponse(
                {
                    "success": True,
                    "message": f"Event '{event}' received and ignored"
                },
                status=200
            )

        # ---------------------------------------------------------
        # 9. Extract payment/order information
        # ---------------------------------------------------------
        payment_entity = (
            payload
            .get("payload", {})
            .get("payment", {})
            .get("entity", {})
        )

        order_entity = (
            payload
            .get("payload", {})
            .get("order", {})
            .get("entity", {})
        )

        razorpay_payment_id = payment_entity.get("id")
        razorpay_order_id = payment_entity.get(
            "order_id"
        ) or order_entity.get("id")

        amount = payment_entity.get("amount")

        # ---------------------------------------------------------
        # 10. Validate order ID
        # ---------------------------------------------------------
        if not razorpay_order_id:
            return JsonResponse(
                {
                    "success": False,
                    "message": "Razorpay order ID not found"
                },
                status=400
            )

        # ---------------------------------------------------------
        # 11. Find booking
        # ---------------------------------------------------------
        try:
            booking = Booking.objects.get(
                razorpay_order_id=razorpay_order_id
            )

        except Booking.DoesNotExist:

            return JsonResponse(
                {
                    "success": False,
                    "message": (
                        "Booking not found for Razorpay order: "
                        f"{razorpay_order_id}"
                    )
                },
                status=404
            )

        # ---------------------------------------------------------
        # 12. Atomic update
        # ---------------------------------------------------------
        with transaction.atomic():

            booking = (
                Booking.objects
                .select_for_update()
                .get(pk=booking.pk)
            )

            # -----------------------------------------------------
            # Already processed
            # -----------------------------------------------------
            if booking.payment_status == "paid":
                return JsonResponse(
                    {
                        "success": True,
                        "message": "Payment already processed",
                        "booking_id": booking.id
                    },
                    status=200
                )

            # -----------------------------------------------------
            # Save Razorpay payment ID
            # -----------------------------------------------------
            if razorpay_payment_id:
                booking.razorpay_payment_id = (
                    razorpay_payment_id
                )

            # -----------------------------------------------------
            # Payment amount
            # Razorpay amount is in paise
            # -----------------------------------------------------
            paid_amount = Decimal("0.00")

            if amount:
                paid_amount = (
                    Decimal(str(amount)) / Decimal("100")
                )

            # -----------------------------------------------------
            # Partial payment
            # -----------------------------------------------------
            if booking.payment_method == "partial_razorpay":

                booking.payment_status = "partial"

                # If your Booking model has these fields,
                # keep these lines.
                if hasattr(booking, "advance_amount"):
                    booking.advance_amount = paid_amount

                if hasattr(booking, "remaining_amount"):
                    booking.remaining_amount = (
                        Decimal(str(booking.total_amount))
                        - paid_amount
                    )

            # -----------------------------------------------------
            # Full payment
            # -----------------------------------------------------
            elif booking.payment_method == "full_razorpay":

                booking.payment_status = "paid"

                if hasattr(booking, "advance_amount"):
                    booking.advance_amount = paid_amount

                if hasattr(booking, "remaining_amount"):
                    booking.remaining_amount = Decimal("0.00")

            # -----------------------------------------------------
            # Save booking
            # -----------------------------------------------------
            booking.save()

        # ---------------------------------------------------------
        # 13. Return success to Razorpay
        # ---------------------------------------------------------
        return JsonResponse(
            {
                "success": True,
                "message": "Razorpay webhook processed successfully",
                "event": event,
                "booking_id": booking.id,
                "razorpay_order_id": razorpay_order_id,
                "razorpay_payment_id": razorpay_payment_id,
            },
            status=200
        )
        
# ============================================================
# CREATE RAZORPAY ORDER
# ============================================================

class CreateRazorpayOrderAPIView(APIView):

    permission_classes = [AllowAny]

    authentication_classes = []

    def post(self, request):

        booking_id = request.data.get(
            "booking_id"
        )

        print("========================================")
        print("RAZORPAY ORDER REQUEST")
        print("booking_id:", booking_id)
        print("user:", request.user)
        print(
            "authenticated:",
            request.user.is_authenticated
        )
        print("========================================")

        if not booking_id:

            return Response(
                {
                    "success": False,
                    "message":
                        "booking_id is required."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ====================================================
        # GET BOOKING
        # ====================================================

        try:

            booking = Booking.objects.select_related(
                "farmhouse"
            ).get(
                booking_id=booking_id
            )

        except Booking.DoesNotExist:

            return Response(
                {
                    "success": False,
                    "message":
                        "Booking not found."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        # ====================================================
        # PAYMENT METHOD
        # ====================================================

        if booking.payment_method == "farmhouse":

            return Response(
                {
                    "success": False,
                    "message":
                        "This booking does not require online payment."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if booking.payment_method not in [
            "partial_razorpay",
            "full_razorpay",
        ]:

            return Response(
                {
                    "success": False,
                    "message":
                        "Invalid payment method."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ====================================================
        # ALREADY PAID
        # ====================================================

        if booking.payment_status in [
            "paid",
            "partial"
        ]:

            return Response(
                {
                    "success": False,
                    "message":
                        "Payment has already been completed for this booking."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ====================================================
        # AMOUNT
        # ====================================================

        total_amount = Decimal(
            str(
                booking.total_amount or 0
            )
        )

        if total_amount <= Decimal("0.00"):

            return Response(
                {
                    "success": False,
                    "message":
                        "Booking amount must be greater than zero."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ====================================================
        # 30% / 100%
        # ====================================================

        if booking.payment_method == "partial_razorpay":

            payment_amount = (
                total_amount *
                Decimal("0.30")
            ).quantize(
                Decimal("0.01")
            )

        else:

            payment_amount = (
                total_amount
            ).quantize(
                Decimal("0.01")
            )

        amount_paise = int(
            payment_amount *
            Decimal("100")
        )

        if amount_paise <= 0:

            return Response(
                {
                    "success": False,
                    "message":
                        "Invalid Razorpay payment amount."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ====================================================
        # CREATE RAZORPAY ORDER
        # ====================================================

        try:

            razorpay_order = (
                razorpay_client.order.create(
                    {
                        "amount":
                            amount_paise,

                        "currency":
                            "INR",

                        "receipt":
                            booking.booking_id,

                        "notes": {

                            "booking_id":
                                booking.booking_id,

                            "farmhouse":
                                booking.farmhouse.name,

                            "payment_method":
                                booking.payment_method,
                        }
                    }
                )
            )

        except Exception as e:

            print(
                "========================================"
            )

            print(
                "RAZORPAY ORDER ERROR"
            )

            print(
                str(e)
            )

            print(
                "========================================"
            )

            return Response(
                {
                    "success": False,
                    "message":
                        "Unable to create Razorpay order.",
                    "error": str(e),
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        # ====================================================
        # SAVE RAZORPAY ORDER ID
        # ====================================================

        booking.razorpay_order_id = (
            razorpay_order["id"]
        )

        booking.save(
            update_fields=[
                "razorpay_order_id"
            ]
        )

        # ====================================================
        # RESPONSE
        # ====================================================

        return Response(
            {
                "success": True,

                "message":
                    "Razorpay order created successfully.",

                "data": {

                    "booking_id":
                        booking.booking_id,

                    "razorpay_order_id":
                        razorpay_order["id"],

                    "razorpay_key":
                        settings.RAZORPAY_KEY_ID,

                    "amount":
                        amount_paise,

                    "amount_rupees":
                        str(payment_amount),

                    "currency":
                        "INR",

                    "name": (
                        request.user.get_full_name()
                        if request.user.is_authenticated
                        else booking.farmhouse.name
                    ),

                    "email": (
                        request.user.email
                        if request.user.is_authenticated
                        else ""
                    ),

                    "description": (
                        f"Farmhouse booking - "
                        f"{booking.farmhouse.name}"
                    ),
                }
            },

            status=status.HTTP_200_OK
        )


# ============================================================
# BOOKING SUCCESS
# ============================================================

from django.shortcuts import render, get_object_or_404


def booking_success(
    request,
    booking_id
):

    booking = get_object_or_404(

        Booking.objects.select_related(
            "farmhouse"
        ),

        booking_id=booking_id,
    )

    return render(
        request,
        "booking_success.html",
        {
            "booking": booking,
        }
    )




# ============================================================
# VERIFY RAZORPAY PAYMENT
# ============================================================

class VerifyRazorpayPaymentAPIView(APIView):

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):

        # ====================================================
        # GET REQUIRED DATA
        # ====================================================

        booking_id = request.data.get("booking_id")
        razorpay_payment_id = request.data.get(
            "razorpay_payment_id"
        )
        razorpay_order_id = request.data.get(
            "razorpay_order_id"
        )
        razorpay_signature = request.data.get(
            "razorpay_signature"
        )

        print("========================================")
        print("RAZORPAY PAYMENT VERIFICATION")
        print("Booking ID:", booking_id)
        print("Payment ID:", razorpay_payment_id)
        print("Order ID:", razorpay_order_id)
        print("========================================")

        # ====================================================
        # VALIDATE REQUIRED DATA
        # ====================================================

        if not all([
            booking_id,
            razorpay_payment_id,
            razorpay_order_id,
            razorpay_signature,
        ]):
            return Response(
                {
                    "success": False,
                    "message": (
                        "Payment verification data is incomplete."
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ====================================================
        # GET BOOKING
        # ====================================================

        try:
            booking = Booking.objects.select_related(
                "farmhouse"
            ).get(
                booking_id=booking_id
            )

        except Booking.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Booking not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        # ====================================================
        # VALIDATE RAZORPAY ORDER
        # ====================================================

        if booking.razorpay_order_id != razorpay_order_id:
            return Response(
                {
                    "success": False,
                    "message": "Razorpay order mismatch.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ====================================================
        # VERIFY RAZORPAY SIGNATURE
        # ====================================================

        try:
            razorpay_client.utility.verify_payment_signature(
                {
                    "razorpay_order_id": razorpay_order_id,
                    "razorpay_payment_id": razorpay_payment_id,
                    "razorpay_signature": razorpay_signature,
                }
            )

        except Exception as e:
            print(
                "Razorpay signature verification failed:",
                str(e),
            )

            # Do not overwrite an already successful payment
            if booking.payment_status not in ["paid", "partial"]:
                booking.payment_status = "failed"
                booking.save(
                    update_fields=["payment_status"]
                )

            return Response(
                {
                    "success": False,
                    "message": (
                        "Payment signature verification failed."
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ====================================================
        # FETCH PAYMENT FROM RAZORPAY
        # ====================================================

        try:
            payment = razorpay_client.payment.fetch(
                razorpay_payment_id
            )

        except Exception as e:
            print("Unable to fetch Razorpay payment:", str(e))

            return Response(
                {
                    "success": False,
                    "message": "Unable to fetch Razorpay payment.",
                    "error": str(e),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ====================================================
        # CHECK PAYMENT BELONGS TO EXPECTED ORDER
        # ====================================================

        if payment.get("order_id") != razorpay_order_id:
            return Response(
                {
                    "success": False,
                    "message": (
                        "Payment does not belong to this Razorpay order."
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ====================================================
        # CALCULATE EXPECTED PAYMENT AMOUNT
        # ====================================================

        total_amount = Decimal(
            str(booking.total_amount or 0)
        ).quantize(
            Decimal("0.01")
        )

        if booking.payment_method == "partial_razorpay":

            # Customer pays 30% in advance
            expected_amount = (
                total_amount * Decimal("0.30")
            ).quantize(
                Decimal("0.01")
            )

            expected_status = "partial"

        elif booking.payment_method == "full_razorpay":

            # Customer pays the full amount
            expected_amount = total_amount.quantize(
                Decimal("0.01")
            )

            expected_status = "paid"

        else:
            return Response(
                {
                    "success": False,
                    "message": "Invalid payment method.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Razorpay amounts are represented in paise
        expected_paise = int(
            expected_amount * Decimal("100")
        )

        # ====================================================
        # VALIDATE PAYMENT AMOUNT
        # ====================================================

        razorpay_amount = int(
            payment.get("amount", 0)
        )

        if razorpay_amount != expected_paise:

            if booking.payment_status not in ["paid", "partial"]:
                booking.payment_status = "failed"
                booking.save(
                    update_fields=["payment_status"]
                )

            return Response(
                {
                    "success": False,
                    "message": "Payment amount mismatch.",
                    "expected_amount": expected_paise,
                    "received_amount": razorpay_amount,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ====================================================
        # CHECK RAZORPAY PAYMENT STATUS
        # ====================================================

        payment_status_from_razorpay = payment.get("status")

        if payment_status_from_razorpay != "captured":
            return Response(
                {
                    "success": False,
                    "message": (
                        "Payment has not been captured yet."
                    ),
                    "payment_status": payment_status_from_razorpay,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ====================================================
        # GET ACTUAL PAYMENT METHOD
        # ====================================================

        razorpay_method = (
            payment.get("method") or ""
        ).lower().strip()

        allowed_methods = {
            "upi",
            "card",
            "netbanking",
            "wallet",
            "emi",
            "paylater",
        }

        if razorpay_method in allowed_methods:
            actual_payment_method = razorpay_method
        else:
            actual_payment_method = "other"

        # ====================================================
        # UPDATE BOOKING AFTER SUCCESSFUL PAYMENT
        # ====================================================

        # Store the Razorpay payment ID
        booking.payment_id = razorpay_payment_id

        # Store the actual payment method returned by Razorpay
        booking.actual_payment_method = actual_payment_method

        # Save partial or full payment status
        booking.payment_status = expected_status

        # Store the amount received
        booking.advance_amount = expected_amount

        # Calculate the remaining amount
        booking.remaining_amount = (
            total_amount - expected_amount
        ).quantize(
            Decimal("0.01")
        )

        # Confirm the booking after successful verification
        booking.status = "confirmed"

        # Save the updated booking fields
        booking.save(
            update_fields=[
                "payment_id",
                "actual_payment_method",
                "payment_status",
                "advance_amount",
                "remaining_amount",
                "status",
            ]
        )

        # ====================================================
        # SUCCESS RESPONSE
        # ====================================================

        return Response(
            {
                "success": True,
                "message": (
                    "Payment successful and booking confirmed."
                ),
                "data": {
                    "booking_id": booking.booking_id,
                    "payment_id": booking.payment_id,
                    "actual_payment_method": (
                        booking.actual_payment_method
                    ),
                    "payment_method": booking.payment_method,
                    "payment_status": booking.payment_status,
                    "status": booking.status,
                    "total_amount": str(total_amount),
                    "advance_amount": str(
                        booking.advance_amount
                    ),
                    "remaining_amount": str(
                        booking.remaining_amount
                    ),
                },
            },
            status=status.HTTP_200_OK,
        )

# ============================================================
# MY BOOKINGS
# ============================================================

class MyBookingsAPIView(ListAPIView):

    serializer_class = BookingSerializer

    permission_classes = [
        IsAuthenticated
    ]

    def get_queryset(self):

        return (
            Booking.objects
            .filter(
                user=self.request.user
            )
            .select_related(
                "farmhouse"
            )
            .order_by(
                "-created_at"
            )
        )


# ============================================================
# BOOKING DETAIL
# ============================================================

class BookingDetailAPIView(
    RetrieveAPIView
):

    serializer_class = BookingSerializer

    permission_classes = [
        IsAuthenticated
    ]

    lookup_field = "booking_id"

    def get_queryset(self):

        return (
            Booking.objects
            .filter(
                user=self.request.user
            )
            .select_related(
                "farmhouse"
            )
        )







from rest_framework import generics, permissions, filters
from rest_framework.pagination import PageNumberPagination

from booking.models import Booking
from booking.serializers import UserBookingListSerializer


class UserBookingPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 50


class UserBookingListAPIView(generics.ListAPIView):
    serializer_class = UserBookingListSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = UserBookingPagination

    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["created_at", "check_in", "check_out", "total_amount"]
    ordering = ["-created_at"]

    def get_queryset(self):
        queryset = (
            Booking.objects
            .filter(user=self.request.user)
            .select_related("farmhouse")
        )

        status = self.request.query_params.get("status")

        valid_statuses = {
            value for value, label in Booking.STATUS_CHOICES
        }

        if status in valid_statuses:
            queryset = queryset.filter(status=status)

        return queryset



def view_invoice(request, booking_id):
    booking = get_object_or_404(
        Booking.objects.select_related("farmhouse", "user"),
        booking_id=booking_id,
    )

    # Create one invoice per booking if it does not exist.
    invoice, created = Invoice.objects.get_or_create(
        booking=booking,
        defaults={"user": booking.user},
    )

    if not invoice.is_active:
        from django.http import Http404
        raise Http404("Invoice not found.")

    context = {
        "booking": booking,
        "invoice": invoice,
    }

    return render(request, "emails/invoice.html", context)


# bookings/views.py

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render

from booking.models import Booking

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render

from booking.models import Booking




from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .models import Booking, CancelReason



@login_required
@require_http_methods(["GET", "POST"])
def user_booking_list(request):
    if request.method == "POST":
        booking_id = request.POST.get("booking_id", "").strip()
        reason_id = request.POST.get("reason", "").strip()
        comment = request.POST.get("comment", "").strip()
        confirmed = request.POST.get("confirm_cancellation") == "yes"

        if not booking_id:
            messages.error(request, "Booking reference is missing.")
            return redirect(request.path)

        if len(comment) > 2000:
            messages.error(request, "The cancellation comment cannot exceed 2000 characters.")
            return redirect(f"{request.path}?booking={booking_id}")

        if not confirmed:
            messages.error(request, "Please confirm that you want to cancel this booking.")
            return redirect(f"{request.path}?booking={booking_id}")

        reason = None
        if reason_id:
            reason = CancelReason.objects.filter(
                pk=reason_id,
                is_active=True,
            ).first()

            if reason is None:
                messages.error(request, "Please select a valid cancellation reason.")
                return redirect(f"{request.path}?booking={booking_id}")

        try:
            with transaction.atomic():
                booking = get_object_or_404(
                    Booking.objects.select_for_update(),
                    booking_id=booking_id,
                    user=request.user,
                )

                if booking.status not in ("pending", "confirmed"):
                    messages.error(
                        request,
                        "Only pending or confirmed bookings can be cancelled.",
                    )
                    return redirect(f"{request.path}?booking={booking_id}")

                # Uses your existing model cancellation method.
                booking.cancel_booking(
                    user=request.user,
                    reason=reason,
                    comment=comment,
                )

            messages.success(request, "Your booking has been cancelled successfully.")

        except ValidationError as exc:
            error_message = (
                exc.messages[0] if getattr(exc, "messages", None)
                else str(exc)
            )
            messages.error(request, error_message)

        return redirect(f"{request.path}?booking={booking_id}")

    # Only show bookings belonging to the logged-in user.
    all_user_bookings = (
        Booking.objects
        .filter(user=request.user)
        .select_related("farmhouse", "user")
        .prefetch_related("cancellation_comments__reason")
        .order_by("-created_at")
    )

    # Summary counts should not change when the user searches or filters.
    total_bookings = all_user_bookings.count()
    confirmed_bookings = all_user_bookings.filter(status="confirmed").count()
    pending_bookings = all_user_bookings.filter(status="pending").count()
    completed_bookings = all_user_bookings.filter(status="completed").count()

    bookings = all_user_bookings

    search = request.GET.get("search", "").strip()
    status = request.GET.get("status", "").strip()

    if search:
        bookings = bookings.filter(
            Q(booking_id__icontains=search)
            | Q(farmhouse__name__icontains=search)
        )

    valid_statuses = {"pending", "confirmed", "cancelled", "completed"}
    if status in valid_statuses:
        bookings = bookings.filter(status=status)

    paginator = Paginator(bookings, 10)
    page_obj = paginator.get_page(request.GET.get("page"))
    
# -------- Refund preview for the selected booking --------
    selected_booking_id = request.GET.get("booking", "").strip()
    refund_preview = None

    if selected_booking_id:
        selected_booking = all_user_bookings.filter(
            booking_id=selected_booking_id
        ).first()

        if selected_booking and selected_booking.status in ("pending", "confirmed"):
            refund_preview = selected_booking.get_refund_preview()
    context = {
        "bookings": page_obj.object_list,
        "page_obj": page_obj,
        "total_bookings": total_bookings,
        "confirmed_bookings": confirmed_bookings,
        "pending_bookings": pending_bookings,
        "completed_bookings": completed_bookings,
        "reasons": CancelReason.objects.filter(is_active=True).order_by("reason"),
        "selected_booking_id": request.GET.get("booking", "").strip(),
        "refund_preview": refund_preview,          # ← add this
    }

    return render(request, "my_bookings.html", context)











from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Booking





@login_required
@require_POST
def cancel_my_booking(request, booking_id):
    booking = get_object_or_404(
        Booking,
        booking_id=booking_id,
        user=request.user,
    )

    reason_id = request.POST.get("reason", "").strip()
    comment = request.POST.get("comment", "").strip()

    reason = None
    if reason_id.isdigit():
        reason = CancelReason.objects.filter(
            pk=int(reason_id),
            is_active=True
        ).first()

    try:
        result = booking.cancel_booking(
            user=request.user,
            reason=reason,
            comment=comment,
            cancelled_by="user",
        )

        messages.success(
            request,
            f"Booking {booking.booking_id} cancelled successfully. "
            f"Refund: ₹{result['refund_amount']} ({result['refund_label']})"
        )

    except ValidationError as e:
        messages.error(request, e.messages[0] if hasattr(e, "messages") else str(e))

    return redirect("user-booking-list")  # or your actual list URL name


from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from .models import Booking

@login_required
def booking_refund_preview(request, booking_id):
    try:
        booking = get_object_or_404(
            Booking,
            booking_id=booking_id,
            user=request.user
        )

        preview = booking.get_refund_preview()

        return JsonResponse({
            "allowed": preview.get("allowed", False),
            "days_before_checkin": preview.get("days_before_checkin"),
            "advance_paid": str(preview.get("advance_paid", "0.00")),
            "refund_amount": str(preview.get("refund_amount", "0.00")),
            "refund_label": preview.get("refund_label", ""),
            "message": preview.get("message", ""),
        })

    except Exception as e:
        # This will help you see the real error in the browser Network tab
        return JsonResponse({
            "allowed": False,
            "message": f"Server error: {str(e)}"
        }, status=500)
        
        
        
        
        
        
        
        
        
        
        
        
        
        
# from decimal import Decimal
# from django.utils import timezone
# from decimal import Decimal
# from django.utils import timezone

# def get_refund_preview(self):
#     """
#     Return refund details without cancelling the booking.
#     Used to show the user how much they will get back.
#     """
#     today = timezone.localdate()
#     days_before = (self.check_in - today).days

#     if days_before < 0:
#         return {
#             "allowed": False,
#             "message": "Cannot cancel a booking after the check-in date.",
#             "refund_amount": Decimal("0.00"),
#         }

#     if days_before >= 30:
#         percent = Decimal("0.95")
#         label = "95%"
#     elif days_before >= 15:
#         percent = Decimal("0.50")
#         label = "50%"
#     else:
#         percent = Decimal("0.00")
#         label = "0% (No refund)"

#     # Prefer the real advance that was paid
#     advance = Decimal(str(self.advance_amount or 0))
#     if advance <= 0:
#         advance = self.get_advance_paid()

#     refund = (advance * percent).quantize(Decimal("0.01"))

#     return {
#         "allowed": True,
#         "days_before_checkin": days_before,
#         "advance_paid": advance,
#         "refund_percent": percent,
#         "refund_amount": refund,
#         "refund_label": label,
#         "message": f"You will receive a {label} refund of ₹{refund}",
#     }
    
# from decimal import Decimal
# from datetime import timedelta

# import razorpay

# from django.conf import settings
# from django.db import transaction
# from django.utils import timezone

# from rest_framework.views import APIView
# from rest_framework.permissions import IsAuthenticated
# from rest_framework.response import Response
# from rest_framework import status
# from rest_framework.generics import ListAPIView, RetrieveAPIView

# from farmhouse.models import Farmhouse
# from rest_framework.permissions import AllowAny
# from rest_framework.authentication import BasicAuthentication

# from coupon.models import Coupon

# from .models import (
#     Booking,
#     BlockedDate,
# )

# from .serializers import (
#     BookingCreateSerializer,
#     BookingSerializer,
# )


# # ============================================================
# # RAZORPAY CLIENT
# # ============================================================

# razorpay_client = razorpay.Client(
#     auth=(
#         settings.RAZORPAY_KEY_ID,
#         settings.RAZORPAY_KEY_SECRET,
#     )
# )


# # ============================================================
# # HELPER
# # ============================================================

# def calculate_booking_price(
#     farmhouse,
#     check_in,
#     check_out,
#     extra_guest_count,
#     coupon_code=""
# ):

#     pricing = getattr(
#         farmhouse,
#         "pricing",
#         None
#     )

#     if not pricing:

#         raise ValueError
#             "Pricing is not configured for this farmhouse."
#         )

#     weekday_price = Decimal(
#         pricing.weekday_price or 0
#     )

#     weekend_price = Decimal(
#         pricing.weekend_price or 0
#     )

#     extra_guest_price = Decimal(
#         pricing.extra_guest_price or 0
#     )

#     weekend_days = (
#         pricing.weekend_days
#         or [4, 5, 6]
#     )

#     subtotal = Decimal("0.00")

#     current_date = check_in

#     nights = 0

#     daily_prices = []

#     while current_date < check_out:

#         if current_date.weekday() in weekend_days:

#             nightly_price = weekend_price

#             price_type = "weekend"

#         else:

#             nightly_price = weekday_price

#             price_type = "weekday"

#         subtotal += nightly_price

#         if extra_guest_count > 0:

#             subtotal += (
#                 extra_guest_price *
#                 extra_guest_count
#             )

#         daily_prices.append({
#             "date": current_date.isoformat(),
#             "price": str(nightly_price),
#             "type": price_type,
#         })

#         nights += 1

#         current_date += timedelta(days=1)

#     subtotal = subtotal.quantize(
#         Decimal("0.01")
#     )

#     # ========================================================
#     # COUPON
#     # ========================================================

#     discount = Decimal("0.00")

#     coupon = None

#     if coupon_code:

#         coupon_code = coupon_code.strip()

#         try:

#             coupon = Coupon.objects.get(
#                 code__iexact=coupon_code,
#                 is_active=True
#             )

#         except Coupon.DoesNotExist:

#             raise ValueError(
#                 "Invalid coupon code."
#             )

#         if hasattr(
#             coupon,
#             "discount_amount"
#         ):

#             discount = Decimal(
#                 coupon.discount_amount or 0
#             )

#         elif hasattr(
#             coupon,
#             "discount"
#         ):

#             discount = Decimal(
#                 coupon.discount or 0
#             )

#         elif hasattr(
#             coupon,
#             "amount"
#         ):

#             discount = Decimal(
#                 coupon.amount or 0
#             )

#         # Percentage discount support
#         elif hasattr(
#             coupon,
#             "discount_percentage"
#         ):

#             percentage = Decimal(
#                 coupon.discount_percentage or 0
#             )

#             discount = (
#                 subtotal *
#                 percentage /
#                 Decimal("100")
#             )

#         if discount > subtotal:

#             discount = subtotal

#     discount = discount.quantize(
#         Decimal("0.01")
#     )

#     # ========================================================
#     # TAX
#     # ========================================================

#     tax_rate = Decimal(
#         pricing.tax_rate or 0
#     )

#     taxable_amount = (
#         subtotal - discount
#     ).quantize(
#         Decimal("0.01")
#     )

#     tax_price = (
#         taxable_amount *
#         tax_rate /
#         Decimal("100")
#     ).quantize(
#         Decimal("0.01")
#     )

#     # ========================================================
#     # TOTAL
#     # ========================================================

#     total_amount = (
#         taxable_amount +
#         tax_price
#     ).quantize(
#         Decimal("0.01")
#     )

#     return {
#         "pricing": pricing,
#         "nights": nights,
#         "subtotal": subtotal,
#         "discount": discount,
#         "tax_price": tax_price,
#         "total_amount": total_amount,
#         "daily_prices": daily_prices,
#         "coupon": coupon,
#     }


# # ============================================================
# # CREATE BOOKING
# # ============================================================

# class BookingCreateAPIView(APIView):

#     # permission_classes = [
#     #     IsAuthenticated
#     # ]
    
#     authentication_classes = []
#     permission_classes = [AllowAny]

#     def post(self, request):

#         serializer = BookingCreateSerializer(
#             data=request.data
#         )

#         serializer.is_valid(
#             raise_exception=True
#         )

#         data = serializer.validated_data

#         farmhouse = data["farmhouse"]

#         check_in = data["check_in"]

#         check_out = data["check_out"]

#         extra_guest_count = data.get(
#             "extra_guest_count",
#             0
#         )

#         payment_method = data[
#             "payment_method"
#         ]

#         coupon_code = (
#             data.get("coupon_code") or ""
#         ).strip()

#         special_requests = (
#             data.get("special_requests") or ""
#         ).strip()

#         # ====================================================
#         # FARMHOUSE
#         # ====================================================

#         if not farmhouse.is_active:

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Farmhouse is not available."
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # ====================================================
#         # EXTRA GUEST VALIDATION
#         # ====================================================

#         if extra_guest_count < 0:

#             extra_guest_count = 0

#         if extra_guest_count > 5:

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Maximum 5 extra guests are allowed."
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # ====================================================
#         # DATE VALIDATION
#         # ====================================================

#         today = timezone.localdate()

#         if check_in < today:

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Check-in cannot be in the past."
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         if check_out <= check_in:

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Check-out must be after check-in."
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         nights = (
#             check_out - check_in
#         ).days

#         if nights <= 0:

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "At least one night is required."
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # ====================================================
#         # BLOCKED DATES
#         # ====================================================

#         blocked = BlockedDate.objects.filter(
#             farmhouse=farmhouse,
#             start_date__lt=check_out,
#             end_date__gt=check_in,
#         ).exists()

#         if blocked:

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Selected dates are blocked."
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # ====================================================
#         # EXISTING BOOKING
#         # ====================================================

#         existing_booking = Booking.objects.filter(
#             farmhouse=farmhouse,
#             status="confirmed",
#             # status__in=[
#             #     "pending",
#             #     "confirmed",
#             # ],
#             check_in__lt=check_out,
#             check_out__gt=check_in,
#         ).exists()

#         if existing_booking:

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Farmhouse is already booked for these dates."
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # ====================================================
#         # PAYMENT POLICY
#         # ====================================================

#         payment_policy = getattr(
#             farmhouse,
#             "payment_policy",
#             None
#         )

#         if payment_method == "farmhouse":

#             if (
#                 payment_policy
#                 and not payment_policy.allow_pay_at_farmhouse
#             ):

#                 return Response(
#                     {
#                         "success": False,
#                         "message":
#                             "Pay at farmhouse is not available."
#                     },
#                     status=status.HTTP_400_BAD_REQUEST
#                 )

#         elif payment_method == "partial_razorpay":

#             if (
#                 payment_policy
#                 and not payment_policy.allow_partial_payment
#             ):

#                 return Response(
#                     {
#                         "success": False,
#                         "message":
#                             "Partial payment is not available."
#                     },
#                     status=status.HTTP_400_BAD_REQUEST
#                 )

#         elif payment_method == "full_razorpay":

#             if (
#                 payment_policy
#                 and not payment_policy.allow_full_payment
#             ):

#                 return Response(
#                     {
#                         "success": False,
#                         "message":
#                             "Full payment is not available."
#                     },
#                     status=status.HTTP_400_BAD_REQUEST
#                 )

#         # ====================================================
#         # CALCULATE PRICE
#         # ====================================================

#         try:

#             pricing_data = calculate_booking_price(
#                 farmhouse=farmhouse,
#                 check_in=check_in,
#                 check_out=check_out,
#                 extra_guest_count=extra_guest_count,
#                 coupon_code=coupon_code,
#             )

#         except ValueError as e:

#             return Response(
#                 {
#                     "success": False,
#                     "message": str(e),
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         except Exception as e:

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Unable to calculate booking price.",
#                     "error": str(e),
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         subtotal = pricing_data["subtotal"]

#         discount = pricing_data["discount"]

#         tax_price = pricing_data["tax_price"]

#         total_amount = pricing_data["total_amount"]

#         # ====================================================
#         # PAYMENT CALCULATION
#         # ====================================================

#         if payment_method == "farmhouse":

#             advance_amount = Decimal(
#                 "0.00"
#             )

#             remaining_amount = (
#                 total_amount
#             )

#         elif payment_method == "partial_razorpay":

#             advance_amount = (
#                 total_amount *
#                 Decimal("0.30")
#             ).quantize(
#                 Decimal("0.01")
#             )

#             remaining_amount = (
#                 total_amount -
#                 advance_amount
#             ).quantize(
#                 Decimal("0.01")
#             )

#         else:

#             advance_amount = (
#                 total_amount
#             )

#             remaining_amount = Decimal(
#                 "0.00"
#             )

#         # ====================================================
#         # CREATE BOOKING
#         # ====================================================

#         try:

#             with transaction.atomic():

#                 booking = Booking.objects.create(

#                     # user=request.user,
#                         user=(
#                         request.user
#                         if request.user.is_authenticated
#                         else None
#                     ),

#                     farmhouse=farmhouse,

#                     check_in=check_in,

#                     check_out=check_out,

#                     special_requests=special_requests,

#                     sub_total=subtotal,

#                     disc_price=discount,

#                     tax_price=tax_price,

#                     total_amount=total_amount,

#                     remaining_amount=remaining_amount,

#                     advance_amount=advance_amount,

#                     payment_method=payment_method,

#                     payment_status="pending",

#                     status="pending",
#                 )

#         except Exception as e:

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Unable to create booking.",
#                     "error": str(e),
#                 },
#                 status=status.HTTP_500_INTERNAL_SERVER_ERROR
#             )

#         # ====================================================
#         # RESPONSE
#         # ====================================================

#         return Response(
#             {
#                 "success": True,

#                 "message":
#                     "Booking created successfully.",

#                 "data": {
#                     "booking_id":
#                         booking.booking_id,

#                     "farmhouse_id":
#                         farmhouse.id,

#                     "farmhouse_name":
#                         farmhouse.name,
                        
                        
#                     "user_id": (
#                         request.user.id
#                         if request.user.is_authenticated
#                         else None
#                     ),

#                     "user_name": (
#                         request.user.get_full_name()
#                         if request.user.is_authenticated
#                         else ""
#                     ),

#                     "user_email": (
#                         request.user.email
#                         if request.user.is_authenticated
#                         else ""
#                     ),

#                     # "user_id":
#                     #     request.user.id,

#                     # "user_name":
#                     #     request.user.get_full_name(),

#                     # "user_email":
#                     #     request.user.email,

#                     "check_in":
#                         booking.check_in.isoformat(),

#                     "check_out":
#                         booking.check_out.isoformat(),

#                     "nights":
#                         nights,

#                     "extra_guest_count":
#                         extra_guest_count,

#                     "subtotal":
#                         str(subtotal),

#                     "discount":
#                         str(discount),

#                     "tax":
#                         str(tax_price),

#                     "total_amount":
#                         str(total_amount),

#                     "advance_amount":
#                         str(advance_amount),

#                     "remaining_amount":
#                         str(remaining_amount),

#                     "payment_method":
#                         booking.payment_method,

#                     "payment_status":
#                         booking.payment_status,

#                     "status":
#                         booking.status,
#                 }
#             },
#             status=status.HTTP_201_CREATED
#         )


# # ============================================================
# # CREATE RAZORPAY ORDER
# # ============================================================
# # ============================================================
# # CREATE RAZORPAY ORDER
# # ============================================================

# class CreateRazorpayOrderAPIView(APIView):

#     # BookingCreateAPIView allows guest bookings,
#     # so Razorpay order creation should also allow guests.
#     permission_classes = [AllowAny]
#     authentication_classes = []

#     def post(self, request):

#         booking_id = request.data.get("booking_id")

#         print("========================================")
#         print("RAZORPAY ORDER REQUEST")
#         print("booking_id:", booking_id)
#         print("user:", request.user)
#         print("authenticated:", request.user.is_authenticated)
#         print("========================================")

#         if not booking_id:
#             return Response(
#                 {
#                     "success": False,
#                     "message": "booking_id is required."
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # ----------------------------------------------------
#         # GET BOOKING
#         # ----------------------------------------------------

#         try:
#             booking = Booking.objects.select_related(
#                 "farmhouse"
#             ).get(
#                 booking_id=booking_id
#             )

#         except Booking.DoesNotExist:

#             return Response(
#                 {
#                     "success": False,
#                     "message": "Booking not found."
#                 },
#                 status=status.HTTP_404_NOT_FOUND
#             )

#         # ----------------------------------------------------
#         # CHECK PAYMENT METHOD
#         # ----------------------------------------------------

#         if booking.payment_method == "farmhouse":

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "This booking does not require online payment."
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         if booking.payment_method not in [
#             "partial_razorpay",
#             "full_razorpay",
#         ]:

#             return Response(
#                 {
#                     "success": False,
#                     "message": "Invalid payment method."
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # ----------------------------------------------------
#         # CHECK ALREADY PAID
#         # ----------------------------------------------------

#         if booking.payment_status in ["paid", "partial"]:

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Payment has already been completed for this booking."
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # ----------------------------------------------------
#         # AMOUNT
#         # ----------------------------------------------------

#         total_amount = Decimal(
#             str(booking.total_amount or 0)
#         )

#         if total_amount <= Decimal("0.00"):

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Booking amount must be greater than zero."
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         if booking.payment_method == "partial_razorpay":

#             payment_amount = (
#                 total_amount * Decimal("0.30")
#             ).quantize(
#                 Decimal("0.01")
#             )

#         else:

#             payment_amount = (
#                 total_amount
#             ).quantize(
#                 Decimal("0.01")
#             )

#         amount_paise = int(
#             payment_amount * Decimal("100")
#         )

#         if amount_paise <= 0:

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Invalid Razorpay payment amount."
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # ----------------------------------------------------
#         # CREATE RAZORPAY ORDER
#         # ----------------------------------------------------

#         try:

#             razorpay_order = razorpay_client.order.create(
#                 {
#                     "amount": amount_paise,

#                     "currency": "INR",

#                     "receipt": booking.booking_id,

#                     "notes": {
#                         "booking_id":
#                             booking.booking_id,

#                         "farmhouse":
#                             booking.farmhouse.name,

#                         "payment_method":
#                             booking.payment_method,
#                     }
#                 }
#             )

#         except Exception as e:

#             print("========================================")
#             print("RAZORPAY ORDER ERROR")
#             print(str(e))
#             print("========================================")

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Unable to create Razorpay order.",
#                     "error": str(e),
#                 },
#                 status=status.HTTP_500_INTERNAL_SERVER_ERROR
#             )

#         # ----------------------------------------------------
#         # SAVE RAZORPAY ORDER ID
#         # ----------------------------------------------------

#         booking.razorpay_order_id = razorpay_order["id"]

#         booking.save(
#             update_fields=[
#                 "razorpay_order_id"
#             ]
#         )

#         # ----------------------------------------------------
#         # RESPONSE
#         # ----------------------------------------------------

#         return Response(
#             {
#                 "success": True,

#                 "message":
#                     "Razorpay order created successfully.",

#                 "data": {
#                     "booking_id":
#                         booking.booking_id,

#                     "razorpay_order_id":
#                         razorpay_order["id"],

#                     "razorpay_key":
#                         settings.RAZORPAY_KEY_ID,

#                     "amount":
#                         amount_paise,

#                     "amount_rupees":
#                         str(payment_amount),

#                     "currency":
#                         "INR",

#                     "name":
#                         (
#                             request.user.get_full_name()
#                             if request.user.is_authenticated
#                             else booking.farmhouse.name
#                         ),

#                     "email":
#                         (
#                             request.user.email
#                             if request.user.is_authenticated
#                             else ""
#                         ),

#                     "description":
#                         (
#                             f"Farmhouse booking - "
#                             f"{booking.farmhouse.name}"
#                         ),
#                 }
#             },

#             status=status.HTTP_200_OK
#         )


# from django.shortcuts import render


# from django.shortcuts import render, get_object_or_404

# from .models import Booking


# def booking_success(request, booking_id):
#     """
#     Booking success page.
#     Works for both logged-in and guest bookings.
#     """

#     booking = get_object_or_404(
#         Booking.objects.select_related(
#             "farmhouse",
#             # "farmhouse__location",
#         ),
#         booking_id=booking_id,
#     )

#     return render(
#         request,
#         "booking_success.html",
#         {
#             "booking": booking,
#         }
#     )
# # ============================================================
# # VERIFY RAZORPAY PAYMENT
# # ============================================================
# # ============================================================
# # VERIFY RAZORPAY PAYMENT
# # ============================================================

# class VerifyRazorpayPaymentAPIView(APIView):

#     permission_classes = [AllowAny]
#     authentication_classes = []

#     def post(self, request):

#         booking_id = request.data.get(
#             "booking_id"
#         )

#         razorpay_payment_id = request.data.get(
#             "razorpay_payment_id"
#         )

#         razorpay_order_id = request.data.get(
#             "razorpay_order_id"
#         )

#         razorpay_signature = request.data.get(
#             "razorpay_signature"
#         )

#         print("========================================")
#         print("RAZORPAY PAYMENT VERIFICATION")
#         print("booking_id:", booking_id)
#         print("payment_id:", razorpay_payment_id)
#         print("order_id:", razorpay_order_id)
#         print("========================================")

#         # ----------------------------------------------------
#         # REQUIRED DATA
#         # ----------------------------------------------------

#         if not all([
#             booking_id,
#             razorpay_payment_id,
#             razorpay_order_id,
#             razorpay_signature,
#         ]):

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Payment verification data is incomplete."
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # ----------------------------------------------------
#         # GET BOOKING
#         # ----------------------------------------------------

#         try:

#             booking = Booking.objects.select_related(
#                 "farmhouse"
#             ).get(
#                 booking_id=booking_id
#             )

#         except Booking.DoesNotExist:

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Booking not found."
#                 },
#                 status=status.HTTP_404_NOT_FOUND
#             )

#         # ----------------------------------------------------
#         # ORDER CHECK
#         # ----------------------------------------------------

#         if booking.razorpay_order_id != razorpay_order_id:

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Razorpay order mismatch."
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # ----------------------------------------------------
#         # SIGNATURE VERIFICATION
#         # ----------------------------------------------------

#         try:

#             razorpay_client.utility.verify_payment_signature(
#                 {
#                     "razorpay_order_id":
#                         razorpay_order_id,

#                     "razorpay_payment_id":
#                         razorpay_payment_id,

#                     "razorpay_signature":
#                         razorpay_signature,
#                 }
#             )

#         except Exception as e:

#             print(
#                 "Razorpay signature verification failed:",
#                 str(e)
#             )

#             booking.payment_status = "failed"

#             booking.save(
#                 update_fields=[
#                     "payment_status"
#                 ]
#             )

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Payment signature verification failed."
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # ----------------------------------------------------
#         # FETCH PAYMENT
#         # ----------------------------------------------------

#         try:

#             payment = razorpay_client.payment.fetch(
#                 razorpay_payment_id
#             )

#         except Exception as e:

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Unable to fetch Razorpay payment.",
#                     "error": str(e),
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # ----------------------------------------------------
#         # EXPECTED AMOUNT
#         # ----------------------------------------------------

#         total_amount = Decimal(
#             str(booking.total_amount or 0)
#         )

#         if booking.payment_method == "partial_razorpay":

#             expected_amount = (
#                 total_amount * Decimal("0.30")
#             ).quantize(
#                 Decimal("0.01")
#             )

#             expected_status = "partial"

#         elif booking.payment_method == "full_razorpay":

#             expected_amount = (
#                 total_amount
#             ).quantize(
#                 Decimal("0.01")
#             )

#             expected_status = "paid"

#         else:

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Invalid payment method."
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         expected_paise = int(
#             expected_amount * Decimal("100")
#         )

#         # ----------------------------------------------------
#         # AMOUNT VALIDATION
#         # ----------------------------------------------------

#         razorpay_amount = int(
#             payment.get("amount", 0)
#         )

#         if razorpay_amount != expected_paise:

#             booking.payment_status = "failed"

#             booking.save(
#                 update_fields=[
#                     "payment_status"
#                 ]
#             )

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Payment amount mismatch.",
#                     "expected_amount":
#                         expected_paise,
#                     "received_amount":
#                         razorpay_amount,
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # ----------------------------------------------------
#         # CAPTURE CHECK
#         # ----------------------------------------------------

#         payment_status_from_razorpay = payment.get(
#             "status"
#         )

#         if payment_status_from_razorpay != "captured":

#             return Response(
#                 {
#                     "success": False,
#                     "message":
#                         "Payment has not been captured yet.",
#                     "payment_status":
#                         payment_status_from_razorpay,
#                 },
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         # ----------------------------------------------------
#         # UPDATE BOOKING
#         # ----------------------------------------------------

#         booking.payment_id = (
#             razorpay_payment_id
#         )

#         booking.payment_status = (
#             expected_status
#         )

#         booking.advance_amount = (
#             expected_amount
#         )

#         booking.remaining_amount = (
#             total_amount - expected_amount
#         ).quantize(
#             Decimal("0.01")
#         )

#         booking.status = "confirmed"

#         booking.save(
#             update_fields=[
#                 "payment_id",
#                 "payment_status",
#                 "advance_amount",
#                 "remaining_amount",
#                 "status",
#             ]
#         )

#         # ----------------------------------------------------
#         # SUCCESS
#         # ----------------------------------------------------

#         return Response(
#             {
#                 "success": True,

#                 "message":
#                     "Payment successful and booking confirmed.",

#                 "data": {
#                     "booking_id":
#                         booking.booking_id,

#                     "payment_id":
#                         booking.payment_id,

#                     "payment_status":
#                         booking.payment_status,

#                     "status":
#                         booking.status,

#                     "advance_amount":
#                         str(
#                             booking.advance_amount
#                         ),

#                     "remaining_amount":
#                         str(
#                             booking.remaining_amount
#                         ),
#                 }
#             },

#             status=status.HTTP_200_OK
#         )

# # ============================================================
# # MY BOOKINGS
# # ============================================================

# class MyBookingsAPIView(ListAPIView):

#     serializer_class = BookingSerializer

#     permission_classes = [
#         IsAuthenticated
#     ]

#     def get_queryset(self):

#         return (
#             Booking.objects
#             .filter(
#                 user=self.request.user
#             )
#             .select_related(
#                 "farmhouse"
#             )
#             .order_by(
#                 "-created_at"
#             )
#         )


# # ============================================================
# # BOOKING DETAIL
# # ============================================================

# class BookingDetailAPIView(
#     RetrieveAPIView
# ):

#     serializer_class = BookingSerializer

#     permission_classes = [
#         IsAuthenticated
#     ]

#     lookup_field = "booking_id"

#     def get_queryset(self):

#         return (
#             Booking.objects
#             .filter(
#                 user=self.request.user
#             )
#             .select_related(
#                 "farmhouse"
#             )
#         )







