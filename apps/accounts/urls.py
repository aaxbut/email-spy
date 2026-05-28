from django.urls import re_path

from apps.accounts.views import (
    StripeSubscriptionView,
    StripeWebHookView,
    ProductsView,
)

urlpatterns = [
    re_path(r'^charge/', StripeSubscriptionView.as_view({'get': 'get'}), name='stripe-charge',),
    re_path(r'^products/', ProductsView.as_view({'get': 'list'}), name='stripe-products',),
    re_path(r'^stripe-webhook/', StripeWebHookView.as_view({'get': 'get', 'post':'post'}), name='stripe-webhook',),
]
