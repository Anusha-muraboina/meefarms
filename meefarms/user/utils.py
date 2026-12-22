import random

from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from .models import RegistrationOTP


def generate_otp():

    return str(
        random.randint(
            100000,
            999999
        )
    )


def send_otp(email, purpose="registration"):

    email = email.lower().strip()

    otp = generate_otp()

    expires_at = (
        timezone.now()
        + timedelta(minutes=10)
    )

    RegistrationOTP.objects.update_or_create(
        email=email,
        defaults={
            "otp": otp,
            "expires_at": expires_at,
        }
    )

    if purpose == "registration":

        subject = (
            "HR Farm Stays - Registration OTP"
        )

        message = f"""
Hello,

Thank you for registering with HR Farm Stays.

Your registration OTP is:

{otp}

This OTP is valid for 10 minutes.

Please do not share this OTP with anyone.

Regards,
HR Farm Stays
"""

    else:

        subject = (
            "HR Farm Stays - Password Reset OTP"
        )

        message = f"""
Hello,

We received a request to reset your password.

Your password reset OTP is:

{otp}

This OTP is valid for 10 minutes.

If you did not request a password reset,
please ignore this email.

Please do not share this OTP with anyone.

Regards,
HR Farm Stays
"""

    try:

        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )

    except Exception:

        RegistrationOTP.objects.filter(
            email=email
        ).delete()

        raise