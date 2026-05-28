from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include, re_path
from django.views.generic import RedirectView
from drf_yasg import openapi
from drf_yasg.views import get_schema_view
from rest_framework import permissions
from rest_framework import authentication
from dj_rest_auth.views import PasswordResetConfirmView, PasswordResetView
from apps.funnels.admin import admin_site
from apps.accounts.views import (
    GoogleLogin,
    GoogleLoginCallback,
    ProfileView,
)

SchemaView = get_schema_view(
    openapi.Info(
        title='API Docs',
        default_version='v1',
    ),
    url='https://email-spy.stage.host.ai/',
    public=True,
    permission_classes=[permissions.AllowAny],
    authentication_classes=[authentication.SessionAuthentication, ]
)
urlpatterns = [
    path('favicon.ico', RedirectView.as_view(url='/static/images/favicon.ico')),

    path("api/v1/auth/", include("dj_rest_auth.urls")),
    re_path(r"^api/v1/auth/accounts/", include("allauth.urls")),
    path("api/v1/auth/registration/", include("dj_rest_auth.registration.urls")),
    # Google sign In
    path("api/v1/auth/google/", GoogleLogin.as_view(), name="google_login"),
    path(
        "api/v1/auth/google/callback/",
        GoogleLoginCallback.as_view(),
        name="google_login_callback",
    ),
    path(
        "api/v1/auth/profile/",
        ProfileView.as_view(),
        name="account_user_profile",
    ),
    re_path(
        r'^password/reset/confirm/(?P<uidb64>[0-9A-Za-z_\-]+)/(?P<token>[0-9A-Za-z]{1,13}-[0-9A-Za-z]{1,32})/$',
        PasswordResetConfirmView.as_view(),
        name='password_reset_confirm'
    ),
    path('password/reset/', PasswordResetView.as_view(), name='rest_password_reset'),

    path('internal/admin/', admin_site.urls),
    # swagger docs
    re_path(r'^api/v1/docs/swagger/$', SchemaView.with_ui('swagger', cache_timeout=0), name='internal-api_docs'),

    re_path(
        r'^api/v1/campaigns/',
        include(
            ('apps.funnels.urls.funnels', 'campaigns'), namespace='campaigns')
    ),
    re_path(
        r'^api/v1/tags/',
        include(
            ('apps.funnels.urls.tags', 'tags'), namespace='tags')
    ),
    re_path(
        r'^api/v1/stripe/',
        include(
            ('apps.accounts.urls', 'stripe'), namespace='stripe')
    ),
]


if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(
        settings.STATIC_URL, document_root=settings.STATIC_ROOT)
