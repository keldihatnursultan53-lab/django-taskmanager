from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from delivery.permissions import is_admin

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    username = serializers.CharField(
        required=True,
        validators=[
            UniqueValidator(
                queryset=User.objects.all(),
                message="Бұл username бос емес. Басқа username таңдаңыз."
            )
        ]
    )
    password = serializers.CharField(
        write_only=True,
        required=True,
        min_length=6
    )
    email = serializers.EmailField(
        required=False,
        allow_blank=True
    )

    class Meta:
        model = User
        fields = ["id", "username", "email", "password", "first_name", "last_name"]
        read_only_fields = ["id"]

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data.get("email", ""),
            password=validated_data["password"],
            first_name=validated_data.get("first_name", ""),
            last_name=validated_data.get("last_name", ""),
        )
        return user


class UserMeSerializer(serializers.ModelSerializer):
    # Сайт үшін API: әкімші ме (admin тобы не суперпайдаланушы)
    is_admin = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "is_staff",
            "is_admin",
            "date_joined",
        ]
        read_only_fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "is_staff",
            "date_joined",
        ]

    def get_is_admin(self, obj):
        return is_admin(obj)