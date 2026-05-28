from rest_framework_nested import routers
from django.urls import path, include
from apps.funnels.views import (
    TagsView
)


router = routers.SimpleRouter()

router.register(r'', TagsView, basename='tags')

urlpatterns = [
    path(r'', include(router.urls)),
]
