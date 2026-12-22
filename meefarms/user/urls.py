from django.urls import path

from . import views


urlpatterns = [

    # ==========================================
    # HTML PAGES
    # ==========================================

    path( "register/", views.register, name="register"),

    path(
        "login/",
        views.login_page,
        name="login"
    ),

    path( "forgot-password/", views.forgot_password, name="forgot-password"),

    path( "verify-otp/", views.verify_otp_page, name="verify-otp"),

    path("reset-password/",views.reset_password_page,name="reset-password"),


    # ==========================================
    # REGISTER API
    # ==========================================

    path("api/register/",views.RegisterAPIView.as_view(),name="register-api"),

    path(
        "api/register/verify-otp/",
        views.VerifyRegistrationOTPAPIView.as_view(),
        name="verify-registration-otp"
    ),

    path(
        "api/register/resend-otp/",
        views.ResendRegistrationOTPAPIView.as_view(),
        name="resend-registration-otp"
    ),


    # ==========================================
    # LOGIN API
    # ==========================================

    path(
        "api/login/",
        views.LoginAPIView.as_view(),
        name="login-api"
    ),

    path(
        "api/logout/",
        views.LogoutAPIView.as_view(),
        
        name="logout-api"
    ),


    # ==========================================
    # FORGOT PASSWORD API
    # ==========================================

    path(
        "api/forgot-password/send-otp/",
        views.ForgotPasswordSendOTPAPIView.as_view(),
        name="forgot-password-send-otp"
    ),

    path(
        "api/forgot-password/verify-otp/",
        views.VerifyForgotPasswordOTPAPIView.as_view(),
        name="verify-forgot-password-otp"
    ),

    path( "api/forgot-password/resend-otp/", views.ResendForgotPasswordOTPAPIView.as_view(), name="resend-forgot-password-otp"),

    path( "api/forgot-password/reset/", views.ResetPasswordAPIView.as_view(), name="reset-password-api"),
    
    path("profile/", views.profile, name="profile"),
]