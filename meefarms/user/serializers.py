from django.contrib.auth import authenticate

from rest_framework import serializers

from .models import User


class RegisterSerializer(serializers.ModelSerializer):

    full_name = serializers.CharField(
        write_only=True
    )

    phone = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=True
    )

    password = serializers.CharField(
        write_only=True,
        min_length=8
    )

    confirm_password = serializers.CharField(
        write_only=True
    )

    class Meta:

        model = User

        fields = [
            "full_name",
            "email",
            "phone",
            "password",
            "confirm_password",
            "profile_image",
        ]

    def validate_email(self, value):

        value = value.lower().strip()

        if User.objects.filter(
            email=value
        ).exists():

            raise serializers.ValidationError(
                "Email already registered."
            )

        return value

    def validate_phone(self, value):

        value = value.strip()

        if value:

            if User.objects.filter(
                phone_number=value
            ).exists():

                raise serializers.ValidationError(
                    "Phone number already registered."
                )

        return value

    def validate(self, attrs):

        if (
            attrs["password"]
            != attrs["confirm_password"]
        ):

            raise serializers.ValidationError({
                "confirm_password":
                    "Passwords do not match."
            })

        return attrs

    def create(self, validated_data):

        full_name = validated_data.pop(
            "full_name"
        )

        phone = validated_data.pop(
            "phone",
            ""
        )

        validated_data.pop(
            "confirm_password"
        )

        password = validated_data.pop(
            "password"
        )

        # Optional phone number
        if not phone:
            phone = None

        username = full_name.strip()

        original_username = username

        counter = 1

        while User.objects.filter(
            username=username
        ).exists():

            username = (
                f"{original_username}{counter}"
            )

            counter += 1

        user = User.objects.create(
            username=username,
            email=validated_data["email"],
            phone_number=phone,
            profile_image=validated_data.get(
                "profile_image"
            ),
        )

        user.set_password(password)

        user.is_active = True

        user.save()

        return user


class LoginSerializer(serializers.Serializer):

    email = serializers.EmailField()

    password = serializers.CharField(
        write_only=True
    )

    def validate(self, attrs):

        email = attrs["email"].lower().strip()

        password = attrs["password"]

        user = authenticate(
            username=email,
            password=password
        )

        if user is None:

            raise serializers.ValidationError(
                "Invalid email or password."
            )

        if not user.is_active:

            raise serializers.ValidationError(
                "Your account is not active."
            )

        attrs["user"] = user

        return attrs