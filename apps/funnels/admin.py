from django.contrib import admin

from apps.core.admin import admin_site

from apps.funnels.models import (
    Brand,
    Country,
    Campaign,
    Domain,
    Funnel,
    Page,
    Subscription,
)


class PageInline(admin.StackedInline):
    model = Page
    extra = 1
    show_change_link = True


class SubscriptionInline(admin.StackedInline):
    model = Subscription
    extra = 1
    show_change_link = True


class FunnelInline(admin.StackedInline):
    model = Funnel
    extra = 1
    show_change_link = True


class CampaignInline(admin.StackedInline):
    model = Campaign
    extra = 1
    show_change_link = True


class CampaignAdmin(admin.ModelAdmin):
    search_fields = (
        'name',
        'description',
        'starting_url',
    )
    list_display = (
        'id',
        'name',
        'starting_url'
    )
    inlines = (
        FunnelInline,
    )
    filter_horizontal = (
        "users",
        "tags"
    )


class FunnelAdmin(admin.ModelAdmin):
    search_fields =  (
        'url',
        'version',
        'campaign__name',
        'campaign__brand__name'
    )
    list_display = (
        'id',
        'campaign',
        'url',
        'version'
    )
    inlines = (
        PageInline,
        SubscriptionInline,
    )


class PageAdmin(admin.ModelAdmin):
    ...

class DomainInline(admin.StackedInline):
    model = Domain
    extra = 1
    show_change_link = True

class BrandAdmin(admin.ModelAdmin):
    inlines = (
        DomainInline,
    )


class CountryAdmin(admin.ModelAdmin):
    ...


class SubscriptionAdmin(admin.ModelAdmin):
    ...

class DomainAdmin(admin.ModelAdmin):
    list_display = (
        'url',
        'brand',
    )


admin_site.register(Campaign, CampaignAdmin)
admin_site.register(Funnel, FunnelAdmin)
admin_site.register(Page, PageAdmin)
admin_site.register(Brand, BrandAdmin)
admin_site.register(Country, CountryAdmin)
admin_site.register(Subscription, SubscriptionAdmin)
admin_site.register(Domain, DomainAdmin)
