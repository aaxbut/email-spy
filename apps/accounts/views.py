import logging
import requests

from urllib.parse import urljoin
from datetime import datetime

from django.urls import reverse
from django.contrib.auth import get_user_model

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import (
    viewsets,
    mixins
)

from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.providers.oauth2.client import OAuth2Client
from dj_rest_auth.registration.views import SocialLoginView
from django.conf import settings
from rest_framework import permissions
from apps.accounts.models import (
    Product,
    Settings,
)

import stripe

from apps.accounts.serializers import ProductSerializer

User = get_user_model()

# This is your test secret API key.
stripe.api_key = settings.STRIPE_SECRET_KEY
logger = logging.getLogger(__name__)


class CustomAppleOAuth2Client(OAuth2Client):
    def __init__(
        self,
        request,
        consumer_key,
        consumer_secret,
        access_token_method,
        access_token_url,
        callback_url,
        _scope,  # This is fix for incompatibility between django-allauth==65.3.1 and dj-rest-auth==7.0.1
        scope_delimiter=" ",
        headers=None,
        basic_auth=False,
    ):
        super().__init__(
            request,
            consumer_key,
            consumer_secret,
            access_token_method,
            access_token_url,
            callback_url,
            scope_delimiter,
            headers,
            basic_auth,
        )


class GoogleLogin(SocialLoginView):
    adapter_class = GoogleOAuth2Adapter
    callback_url = settings.GOOGLE_OAUTH_CALLBACK_URL
    client_class = CustomAppleOAuth2Client


class GoogleLoginCallback(APIView):

    def post(self, request, *args, **kwargs):
        """
        If you are building a fullstack application (eq. with React app next to Django)
        you can place this endpoint in your frontend application to receive
        the JWT tokens there - and store them in the state
        """
        code = request.data.get("code")
        if code is None:
            return Response(status=status.HTTP_400_BAD_REQUEST)

        # Remember to replace the localhost:8000 with the actual domain name before deployment
        token_endpoint_url = urljoin(settings.GOOGLE_OAUTH_BACKEND_CALLBACK_URL, reverse("google_login"))

        response = requests.post(url=token_endpoint_url, data={"code": code})
        if response.status_code == status.HTTP_400_BAD_REQUEST:
            return Response(response.json(), status=status.HTTP_400_BAD_REQUEST)
        return Response(response.json(), status=status.HTTP_200_OK)

class ProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated,]
    def get(self, request, *args, **kwargs):
        return Response({}, status=status.HTTP_200_OK)


def invoice_paid_parse(data: dict):
    parsed_product = {}
    line = data.get('data', {}).get("object", {}).get('lines', {}).get('data', [])
    if len(line) > 0:
        line = line[0]
    if isinstance(line, dict):
        period = line.get('period')
        expires = period.get('end')
        product_code = line.get('price', {}).get('id')
        if product_code and Product.objects.filter(code=product_code).exists():
            product = Product.objects.filter(code=product_code).first()
            parsed_product['product_name'] = product
            return product, expires
    return None, None

def full_fill_complete_session(session_id):
    checkout_session = stripe.checkout.Session.retrieve(session_id, expand = ['line_items'],)
    data = checkout_session.list_line_items()
    if checkout_session.payment_status == 'paid':
        if len(data.get('data')) > 0:
            price_id = data.get('data')[0].get('price').get('id')
            return price_id

def subscription_deleted_parse(data: dict):
    line = data.get('data', {}).get('object', {}).get('items', {}).get('data', [])
    if len(line) > 0:
        line = line[0]
    if isinstance(line, dict):
        product_code = line.get('price', {}).get('id')
        if product_code and Product.objects.filter(code=product_code).exists():
            product = Product.objects.filter(code=product_code).first()
            return product
    return None


class StripeWebHookView(viewsets.GenericViewSet):
    permission_classes = [permissions.AllowAny,]

    def get(self, request, *args, **kwargs):

        return Response({}, status=status.HTTP_303_SEE_OTHER)

    """
        1 cus_RqrVJPo5quKe6c checkout.session.completed
        None cus_RqrVJPo5quKe6c payment_method.attached
        None cus_RqrVJPo5quKe6c charge.succeeded
        None None customer.created
        None None customer.updated
        None cus_RqrVJPo5quKe6c customer.subscription.updated
        None cus_RqrVJPo5quKe6c payment_intent.succeeded
        None cus_RqrVJPo5quKe6c customer.subscription.created
        None cus_RqrVJPo5quKe6c invoice.created
        None cus_RqrVJPo5quKe6c invoice.finalized
        None cus_RqrVJPo5quKe6c invoice.updated
        None cus_RqrVJPo5quKe6c payment_intent.created
        None cus_RqrVJPo5quKe6c invoice.paid
        None cus_RqrVJPo5quKe6c invoice.payment_succeeded
    """
    def post(self, request, *args, **kwargs):
        data = request.data
        print(f'{request.data}')
        customer_id = data.get('data', {}).get("object", {}).get('customer')
        item_type = data.get('type')

        if item_type == 'invoice.paid':
            product, expires_at = invoice_paid_parse(data)
            if not product or not expires_at:
                logger.error(f'Parsion Error Event :: invoice.paid : {data}')
                return Response({}, status=status.HTTP_200_OK)
            print(f'Product : {product} Expired at : {expires_at} type: invoice.paid')
            settings = Settings.objects.filter(customer_id=customer_id).first()
            settings.expires_at = datetime.fromtimestamp(expires_at)
            settings.save()

        if item_type == 'checkout.session.completed':
            user_id = data.get('data', {}).get("object", {}).get("metadata", {}).get("user_id")
            user = User.objects.filter(id=user_id).first()
            user.settings.customer_id = customer_id
            session_id = data.get('data', {}).get('object', {}).get('id')
            price_id = full_fill_complete_session(session_id)
            if price_id:
                product = Product.objects.filter(code=price_id).first()
                user.settings.credits = user.settings.credits + product.credits
            user.settings.save()

        if item_type == 'customer.subscription.deleted':
            settings = Settings.objects.filter(customer_id=customer_id).first()
            if settings:
                settings.expires_at = None
                # settings.customer_id = None
                product = subscription_deleted_parse(data)
                if product:
                    if settings.credits > product.credits:
                        settings.credits = settings.credits - product.credits
                    else:
                        settings.credits = 0
                settings.save()

        return Response({}, status=status.HTTP_200_OK)


class StripeSubscriptionView(viewsets.GenericViewSet):
    permission_classes = [permissions.IsAuthenticated,]

    def get(self, request, *args, **kwargs):
        code = request.GET.get("code")
        product = Product.objects.filter(code=code).first()

        if hasattr(request.user, 'settings'):
            customer = request.user.settings.customer_id
        else:
            customer = None

        if not product:
            return Response(status=status.HTTP_404_NOT_FOUND, data={"error": "No such product"})
        try:
            obj = {
                "line_items": [
                    {
                        'price': product.code,
                        'quantity': 1,
                    },
                ],
                "mode": product.type,
                "metadata": {'user_id': request.user.id, },
                "success_url": settings.STRIPE_SUCCESS_URL,
                "cancel_url": settings.STRIPE_CANCEL_URL,
            }
            if customer:
                obj["customer"] = customer
            print(obj)
            checkout_session = stripe.checkout.Session.create(**obj)
        except Exception as e:
            return Response(status=status.HTTP_400_BAD_REQUEST, data={"error": f"{e}"})
        print(f'URL :: {checkout_session.url}')
        return Response(status=status.HTTP_200_OK, data={"url": f"{checkout_session.url}"})

    def post(self, request, *args, **kwargs):
        print(f'DATA :: {request.data}')

        return Response({}, status=status.HTTP_303_SEE_OTHER)


class ProductsView(viewsets.GenericViewSet, mixins.ListModelMixin):

    serializer_class = ProductSerializer
    queryset = Product.objects.all()
    permission_classes = (permissions.IsAuthenticated, )


    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            # queryset just for schema generation metadata
            return Product.objects.none()
        qs = super().get_queryset()
        return qs
