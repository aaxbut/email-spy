from rest_framework import serializers

from apps.funnels.models import (
    Funnel,
    Campaign,
    Page,
    Subscription,
    Tag
)


class PageShortSerializer(serializers.ModelSerializer):

    class Meta:
        model = Page
        fields = (
            'id',
            'step',
            'is_paywall',
            'thumbnail',
        )


class SubscriptionSerializer(serializers.ModelSerializer):

    class Meta:
        model = Subscription
        fields = (
            'id',
            'title',
            'duration',
            'price',
        )

class PageSerializer(serializers.ModelSerializer):

    class Meta:
        model = Page
        fields = (
            'id',
            'step',
            'is_paywall',
            'thumbnail',
            'screenshot',
            'url',
        )


class FunnelSerializer(serializers.ModelSerializer):

    pages = PageShortSerializer(many=True, read_only=True)
    country = serializers.SerializerMethodField(method_name='get_country')

    def get_country(self, obj):
        if obj.country:
            return obj.country.name
        return None

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        pages = ret.get('pages')
        if pages:
            ret['pages'] = pages[:8]
        return ret

    class Meta:
        model = Funnel
        fields = (
            'id',
            'pages',
            'country',
            'is_done',
            'version',
            'seen'
        )


class VersionSerializer(serializers.Serializer):
    id = serializers.CharField(read_only=True)
    version = serializers.IntegerField(read_only=True)

    class Meta:
        model = Funnel
        fields = (
            'id',
            'version'
        )


class PageEditSerializer(serializers.ModelSerializer):

    class Meta:
        model = Page
        fields = (
            'id',
            'funnel',
            'step',
            'is_paywall',
            'screenshot',
            'url',
        )

class CampaignFileUploadSerializer(serializers.Serializer):
    file = serializers.FileField()


class TagSerializer(serializers.ModelSerializer):

    class Meta:
        model = Tag
        fields = (
            'id',
            'name',
            'color',
        )


class FunnelFullPageSerializer(serializers.ModelSerializer):
    domain = serializers.CharField(source='campaign.domain.url')
    brand = serializers.SerializerMethodField(method_name='get_brand_name')
    name = serializers.CharField(source='campaign.name')
    pages = PageSerializer(many=True, read_only=True)
    country = serializers.SerializerMethodField(method_name='get_country')
    subscriptions = SubscriptionSerializer(many=True, read_only=True)
    tags = TagSerializer(source="campaign.tags", many=True, read_only=True)

    def get_country(self, obj):
        if obj.country:
            return obj.country.name
        return None

    def get_brand_name(self, obj):
        if obj.campaign and obj.campaign.brand:
            return obj.campaign.brand.name
        return None


    class Meta:
        model = Funnel
        fields = (
            'id',
            'pages',
            'domain',
            'brand',
            'name',
            'country',
            'is_done',
            'version',
            'seen',
            'subscriptions',
            'tags'
        )

class CampaignSerializer(serializers.ModelSerializer):

    brand = serializers.CharField(source='brand.name', allow_null=True)
    domain = serializers.CharField(source='domain.url')
    last_version = serializers.SerializerMethodField(method_name='get_last_version')
    is_unlocked = serializers.BooleanField()
    tags = TagSerializer(many=True, read_only=True)

    def get_last_version(self, obj):
        return FunnelSerializer(obj.last_version).data

    class Meta:
        model = Campaign
        fields = (
            'id',
            'name',
            'brand',
            'domain',
            'last_version',
            'is_unlocked',
            'cost',
            'tags'
        )
