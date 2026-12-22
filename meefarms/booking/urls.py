# bookings/api_urls.py

from django.urls import path

from .views import (
    BookingCreateAPIView,
    CreateRazorpayOrderAPIView,
    VerifyRazorpayPaymentAPIView,
    MyBookingsAPIView,
    BookingDetailAPIView,
    booking_success,
    BlockedDatesAPIView,
    RazorpayWebhookAPIView,
    view_invoice,
    user_booking_list,
    UserBookingListAPIView,
    cancel_my_booking,
    booking_refund_preview
    
)
# from coupon.views import (

#     ApplyCouponAPIView,
# )

urlpatterns = [

    path(
        "api/booking/create/",
        BookingCreateAPIView.as_view(),
        name="booking-create"
    ),
    
    path(
        "payments/webhook/",
        RazorpayWebhookAPIView,
        name="razorpay-webhook",
    ),
    
    path(
        "success/<str:booking_id>/",
        booking_success,
        name="booking-success",
    ),


    path(
        "create-razorpay-order/",
        CreateRazorpayOrderAPIView.as_view(),
        name="create-razorpay-order"
    ),

    path(
        "verify-razorpay-payment/",
        VerifyRazorpayPaymentAPIView.as_view(),
        name="verify-razorpay-payment"
    ),

    path(
        "booking/my-bookings/",
        MyBookingsAPIView.as_view(),
        name="my-bookings"
    ),

    path(
        "booking/<str:booking_id>/",
        BookingDetailAPIView.as_view(),
        name="booking-detail"
    ),
    
    
    path(
        "api/farmhouse/<str:farmhouse_id>/blocked-dates/",
        BlockedDatesAPIView.as_view(),
        name="blocked_dates",
    ),
    
    
    path(
        "invoice/<str:booking_id>/",
        view_invoice,
        name="view_invoice",
    ),
    
    path(
        "api/my-bookings/",
        UserBookingListAPIView.as_view(),
        name="user-booking-list-api",
    ),

    # HTML: renders the user's bookings page
    path(
        "my-bookings/",
        user_booking_list,
        name="user-booking-list",
    ),
    
    path(
        "my-bookings/<str:booking_id>/cancel/",
        cancel_my_booking,
        name="cancel-my-booking",
    ),
    
    
    path(
        "<str:booking_id>/refund-preview/",
        booking_refund_preview,
        name="booking-refund-preview"
    ),
    # path(
    #     "api/my-bookings/",
    #     UserBookingListAPIView.as_view(),
    #     name="user-booking-list-api",
    # ),
    
#     path(
#     "api/coupon/apply/",
#     ApplyCouponAPIView.as_view(),
#     name="apply-coupon",
# ),

 
]