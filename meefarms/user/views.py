from django.shortcuts import render

# Create your views here.
from django.shortcuts import render
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import User, RegistrationOTP
from .serializers import (
    RegisterSerializer,
    LoginSerializer
)
from .utils import send_otp
from rest_framework.permissions import AllowAny
from rest_framework.authentication import BasicAuthentication

from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

# =========================================================
# HTML PAGES
# =========================================================

def register(request):

    return render(
        request,
        "register.html"
    )


def login_page(request):

    return render(
        request,
        "login.html"
    )


def forgot_password(request):

    return render(
        request,
        "forgot_password.html"
    )


def verify_otp_page(request):

    return render(
        request,
        "verify_otp.html"
    )


def reset_password_page(request):

    return render(
        request,
        "reset_password.html"
    )


# =========================================================
# REGISTER API
# =========================================================

class RegisterAPIView(APIView):
    
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):

        serializer = RegisterSerializer(
            data=request.data
        )

        if not serializer.is_valid():

            return Response(
                {
                    "success": False,
                    "errors": serializer.errors
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        email = (
            serializer.validated_data["email"]
            .lower()
            .strip()
        )

        # Double check email
        if User.objects.filter(
            email=email
        ).exists():

            return Response(
                {
                    "success": False,
                    "error":
                        "An account with this email already exists."
                },
                status=400
            )

        # Store registration data
        registration_data = request.data.dict()

        registration_data["email"] = email

        # Uploaded files should not be placed
        # inside Django session
        registration_data.pop(
            "profile_image",
            None
        )

        request.session[
            "registration_data"
        ] = registration_data

        request.session[
            "registration_email"
        ] = email

        try:

            send_otp(
                email,
                "registration"
            )

        except Exception:

            return Response(
                {
                    "success": False,
                    "error":
                        "Unable to send OTP email."
                },
                status=500
            )

        return Response(
            {
                "success": True,
                "message":
                    "OTP sent successfully.",
                "email": email,
                "redirect_url":
                    "/user/verify-otp/?type=registration"
            },
            status=200
        )


# =========================================================
# VERIFY REGISTRATION OTP
# =========================================================

class VerifyRegistrationOTPAPIView(APIView):
    
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):

        email = request.data.get(
            "email"
        )

        otp = request.data.get(
            "otp"
        )

        if not email:

            return Response(
                {
                    "success": False,
                    "error":
                        "Email is required."
                },
                status=400
            )

        if not otp:

            return Response(
                {
                    "success": False,
                    "error":
                        "OTP is required."
                },
                status=400
            )

        email = email.lower().strip()

        try:

            otp_record = RegistrationOTP.objects.get(
                email=email
            )

        except RegistrationOTP.DoesNotExist:

            return Response(
                {
                    "success": False,
                    "error":
                        "OTP not found. Please request a new OTP."
                },
                status=400
            )

        if otp_record.is_expired():

            otp_record.delete()

            return Response(
                {
                    "success": False,
                    "error":
                        "OTP has expired."
                },
                status=400
            )

        if str(otp_record.otp) != str(otp):

            return Response(
                {
                    "success": False,
                    "error":
                        "Invalid OTP."
                },
                status=400
            )

        registration_data = request.session.get(
            "registration_data"
        )

        if not registration_data:

            return Response(
                {
                    "success": False,
                    "error":
                        "Registration session expired. Please register again."
                },
                status=400
            )

        registration_data["email"] = email

        serializer = RegisterSerializer(
            data=registration_data
        )

        if not serializer.is_valid():

            return Response(
                {
                    "success": False,
                    "errors":
                        serializer.errors
                },
                status=400
            )

        user = serializer.save()

        user.is_active = True

        user.save(
            update_fields=[
                "is_active"
            ]
        )

        # Delete OTP
        otp_record.delete()

        # Clear registration session
        request.session.pop(
            "registration_data",
            None
        )

        request.session.pop(
            "registration_email",
            None
        )

        # Login automatically
        auth_login(
            request,
            user
        )

        return Response(
            {
                "success": True,
                "message":
                    "Registration completed successfully.",
                "redirect_url": "/"
            },
            status=201
        )


# =========================================================
# RESEND REGISTRATION OTP
# =========================================================

class ResendRegistrationOTPAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    def post(self, request):

        email = request.data.get(
            "email"
        )

        if not email:

            return Response(
                {
                    "success": False,
                    "error":
                        "Email is required."
                },
                status=400
            )

        email = email.lower().strip()

        if User.objects.filter(
            email=email
        ).exists():

            return Response(
                {
                    "success": False,
                    "error":
                        "An account with this email already exists."
                },
                status=400
            )

        try:

            send_otp(
                email,
                "registration"
            )

        except Exception:

            return Response(
                {
                    "success": False,
                    "error":
                        "Unable to send OTP."
                },
                status=500
            )

        return Response(
            {
                "success": True,
                "message":
                    "New OTP sent successfully."
            }
        )


# =========================================================
# LOGIN
# =========================================================

class LoginAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):

        serializer = LoginSerializer(
            data=request.data
        )

        if not serializer.is_valid():

            return Response(
                {
                    "success": False,
                    "errors":
                        serializer.errors
                },
                status=400
            )

        user = serializer.validated_data[
            "user"
        ]

        auth_login(
            request,
            user
        )

        return Response(
            {
                "success": True,
                "message":
                    "Login successful.",
                "redirect_url": "/"
            }
        )


# =========================================================
# LOGOUT
# =========================================================

# class LogoutAPIView(APIView):
#     authentication_classes = []
#     permission_classes = [AllowAny]
#     def post(self, request):

#         logout(request)

#         return Response(
#             {
#                 "success": True,
#                 "message":
#                     "Logout successful.",
#                 "redirect_url": "/"
#             }
#         )
class LogoutAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        logout(request)
        return redirect("home")

# =========================================================
# FORGOT PASSWORD - SEND OTP
# =========================================================

class ForgotPasswordSendOTPAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    def post(self, request):

        email = request.data.get(
            "email"
        )

        if not email:

            return Response(
                {
                    "success": False,
                    "error":
                        "Email is required."
                },
                status=400
            )

        email = email.lower().strip()

        if not User.objects.filter(
            email=email
        ).exists():

            return Response(
                {
                    "success": False,
                    "error":
                        "No account found with this email."
                },
                status=400
            )

        try:

            send_otp(
                email,
                "forgot_password"
            )

        except Exception:

            return Response(
                {
                    "success": False,
                    "error":
                        "Unable to send OTP."
                },
                status=500
            )

        request.session[
            "reset_email"
        ] = email

        request.session[
            "password_reset_verified"
        ] = False

        return Response(
            {
                "success": True,
                "message":
                    "Password reset OTP sent successfully.",
                "email": email,
                "redirect_url":
                    "/user/verify-otp/?type=forgot"
            }
        )


# =========================================================
# VERIFY FORGOT PASSWORD OTP
# =========================================================

class VerifyForgotPasswordOTPAPIView(APIView):
    
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):

        email = request.data.get(
            "email"
        )

        otp = request.data.get(
            "otp"
        )

        if not email or not otp:

            return Response(
                {
                    "success": False,
                    "error":
                        "Email and OTP are required."
                },
                status=400
            )

        email = email.lower().strip()

        try:

            otp_record = RegistrationOTP.objects.get(
                email=email
            )

        except RegistrationOTP.DoesNotExist:

            return Response(
                {
                    "success": False,
                    "error":
                        "OTP not found."
                },
                status=400
            )

        if otp_record.is_expired():

            otp_record.delete()

            return Response(
                {
                    "success": False,
                    "error":
                        "OTP has expired."
                },
                status=400
            )

        if str(otp_record.otp) != str(otp):

            return Response(
                {
                    "success": False,
                    "error":
                        "Invalid OTP."
                },
                status=400
            )

        if not User.objects.filter(
            email=email
        ).exists():

            return Response(
                {
                    "success": False,
                    "error":
                        "User not found."
                },
                status=404
            )

        request.session[
            "reset_email"
        ] = email

        request.session[
            "password_reset_verified"
        ] = True

        otp_record.delete()

        return Response(
            {
                "success": True,
                "message":
                    "OTP verified successfully.",
                "redirect_url":
                    "/user/reset-password/"
            }
        )


# =========================================================
# RESEND FORGOT PASSWORD OTP
# =========================================================

class ResendForgotPasswordOTPAPIView(APIView):
    
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):

        email = request.data.get(
            "email"
        )

        if not email:

            return Response(
                {
                    "success": False,
                    "error":
                        "Email is required."
                },
                status=400
            )

        email = email.lower().strip()

        if not User.objects.filter(
            email=email
        ).exists():

            return Response(
                {
                    "success": False,
                    "error":
                        "No account found."
                },
                status=400
            )

        try:

            send_otp(
                email,
                "forgot_password"
            )

        except Exception:

            return Response(
                {
                    "success": False,
                    "error":
                        "Unable to send OTP."
                },
                status=500
            )

        return Response(
            {
                "success": True,
                "message":
                    "New OTP sent successfully."
            }
        )


# =========================================================
# RESET PASSWORD
# =========================================================

class ResetPasswordAPIView(APIView):
    
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):

        password = request.data.get(
            "password"
        )

        confirm_password = request.data.get(
            "confirm_password"
        )

        if not password or not confirm_password:

            return Response(
                {
                    "success": False,
                    "error":
                        "Password and confirm password are required."
                },
                status=400
            )

        if password != confirm_password:

            return Response(
                {
                    "success": False,
                    "error":
                        "Passwords do not match."
                },
                status=400
            )

        if len(password) < 8:

            return Response(
                {
                    "success": False,
                    "error":
                        "Password must contain at least 8 characters."
                },
                status=400
            )

        email = request.session.get(
            "reset_email"
        )

        verified = request.session.get(
            "password_reset_verified"
        )

        if not email or not verified:

            return Response(
                {
                    "success": False,
                    "error":
                        "Please verify OTP first."
                },
                status=400
            )

        try:

            user = User.objects.get(
                email=email
            )

        except User.DoesNotExist:

            return Response(
                {
                    "success": False,
                    "error":
                        "User not found."
                },
                status=404
            )

        user.set_password(
            password
        )

        user.save()

        request.session.pop(
            "reset_email",
            None
        )

        request.session.pop(
            "password_reset_verified",
            None
        )

        return Response(
            {
                "success": True,
                "message":
                    "Password reset successfully.",
                "redirect_url":
                    "/user/login/"
            }
        )
        
        


from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib import messages

from .models import User


@login_required(login_url="login")
def profile(request):
    
    

    user = request.user

    if request.method == "POST":

        username = request.POST.get("username", "").strip()
        phone_number = request.POST.get("phone_number", "").strip()
        profile_image = request.FILES.get("profile_image")

        # ==========================================
        # VALIDATION
        # ==========================================

        if not username:
            messages.error(
                request,
                "Username cannot be empty."
            )
            return redirect("profile")

        # ==========================================
        # CHECK USERNAME
        # ==========================================

        username_exists = User.objects.filter(
            username=username
        ).exclude(
            id=user.id
        ).exists()

        if username_exists:

            messages.error(
                request,
                "This username is already taken."
            )

            return redirect("profile")

        # ==========================================
        # CHECK PHONE NUMBER
        # ==========================================

        if phone_number:

            phone_exists = User.objects.filter(
                phone_number=phone_number
            ).exclude(
                id=user.id
            ).exists()

            if phone_exists:

                messages.error(
                    request,
                    "This phone number is already registered."
                )

                return redirect("profile")

        # ==========================================
        # UPDATE USER
        # ==========================================

        user.username = username
        user.phone_number = phone_number or None

        if profile_image:
            user.profile_image = profile_image

        user.save()

        messages.success(
            request,
            "Your profile has been updated successfully."
        )

        return redirect("profile")

    return render(
        request,
        "profile.html",
        {
            "profile_user": user
        }
    )