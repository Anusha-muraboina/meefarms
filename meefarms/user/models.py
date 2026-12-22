from django.db import models
from django.contrib.auth.models import AbstractUser
from datetime import timedelta
from django.utils import timezone


class User(AbstractUser):

    username = models.CharField(
        max_length=150,
        unique=True
    )

    email = models.EmailField(
        unique=True
    )

    phone_number = models.CharField(
        max_length=15,
        unique=True,
        null=True,
        blank=False,
    )

    profile_image = models.ImageField(
        upload_to="profile_images/",
        null=True,
        blank=True
    )


    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]
    def __str__(self):
        return self.username


class RegistrationOTP(models.Model):

    email = models.EmailField(
        unique=True
    )

    otp = models.CharField(
        max_length=6
    )

    expires_at = models.DateTimeField()

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.email

    def is_expired(self):
        return timezone.now() > self.expires_at

    def set_expiry(self):
        self.expires_at = (
            timezone.now() + timedelta(minutes=10)
        )