from django.utils import timezone
from rest_framework import serializers
from dj_rest_auth.serializers import UserDetailsSerializer
from django.contrib.auth import get_user_model
from apps.accounts.models import Settings

User = get_user_model()

class UserSerializer(UserDetailsSerializer):
    credits = serializers.SerializerMethodField(
        method_name='get_credits'
    )

    is_subscribed = serializers.SerializerMethodField(
        method_name='get_is_subscribed'
    )

    def get_is_subscribed(self, obj):
        if not hasattr(obj, 'settings'):
            settings = Settings(user=obj)
            settings.save()

        if obj and obj.settings:
            if obj.settings.expires_at:
                return obj.settings.expires_at > timezone.now()
        return False

    def get_credits(self, obj):
        print(type(obj))
        print(f'obj: {obj.__class__}')
        print(f'obj: {obj}')
        if not hasattr(obj, 'settings'):
            settings = Settings(user=obj)
            settings.save()
        if obj and obj.settings:
            if obj.settings.credits:
                return obj.settings.credits
        return 0

    class Meta:
        model = User
        fields = (
            "pk",
            "username",
            "email",
            "first_name",
            "last_name",
            "is_active",
            "is_staff",
            "credits",
            "is_subscribed"
        )