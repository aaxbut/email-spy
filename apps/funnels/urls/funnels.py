from django.urls import include, path
from rest_framework_nested import routers

from apps.funnels.views import (
    CampaignView,
    FunnelView,
    PagesView,
    TagsCampaignView,
    VersionsView,
)

router = routers.SimpleRouter()

"""
    /api/v1/campaigns/
        ```
        {
    "count": 2,
    "limit": 20,
    "offset": 0,
    "next": null,
    "previous": null,
    "results": [
        {
            "id": "a59fc16b-7e13-4d25-8b15-7fc8fe219cea",
            "name": "Test1",
            "company": "Test",
            "domain": "http://mai.ru",
            "starting_url": null,
            "last_version": {
                "id": "3de36d5c-8f48-4a00-8337-156ac9e9e76b",
                "pages": [],
                "country": "antalya",
                "is_done": false,
                "version": 4
            },
            "is_unlocked": false
        },
        {
            "id": "b9e13272-1453-409a-b669-c40490dce471",
            "name": "Test2",
            "company": "Test",
            "domain": "http://mai.ru",
            "starting_url": null,
            "last_version": {
                "id": "a0002162-cb2d-4403-b39a-9e938fc13ebf",
                "pages": [
                    {
                        "id": "a9c8306f-6f89-41f0-b9a8-40f57cfac423",
                        "is_paywall": false,
                        "thumbnail": "https://webfunnelspy.blob.core.windows.net/webfunnelspystatic/webfunnelspystatic/email_spy/funnel/a0002162-cb2d-4403-b39a-9e938fc13ebf-1/page/a9c8306f-6f89-41f0-b9a8-40f57cfac423/thumbnail/1ec80a0a-a5c9-4976-98c3-969c788fd3ec.png"
                    }
                ],
                "country": "antalya",
                "is_done": false,
                "version": 1
            },
            "is_unlocked": false
        }
    ]
}
        ```
    /api/v1/campaigns/<campaigns-id>/versions
    /api/v1/campaigns/<campaigns-id>/web-funnels/
    /api/v1/campaigns/<campaigns-id>/web-funnels/<web-funnels-id>
"""


router.register(r'', CampaignView, basename='campaign')

funnel_route = routers.NestedSimpleRouter(router, '', lookup='campaign')

funnel_route.register(
    r'web-funnels',
    FunnelView,
    basename='web-funnels'
)

funnel_route.register(
    r'versions',
    VersionsView,
    basename='versions'
)

funnel_route.register(
    r'tags',
    TagsCampaignView,
    basename='tags'
)

pages_route = routers.NestedSimpleRouter(funnel_route, r'web-funnels', lookup='funnel')
pages_route.register(
    r'pages',
    PagesView,
    basename='pages'
)

urlpatterns = [
    path(r'', include(router.urls)),
    path(r'', include(funnel_route.urls)),
    path(r'', include(pages_route.urls)),
]
