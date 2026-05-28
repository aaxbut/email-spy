# **Params**
# - (optional) `query` -- поисковый запрос. Применяется к Starting URL, domain, company name
# - (optional) `sort_by` -- one of: `company name, domain, seen_timestamp`. Default: `seen_timestamp`
# - (optional) `sort_order` -- `asc, desc`
# - (optional) `limit`
# - (optional) `offset`
#
# **Response**
# ```json
# {[
#   {
#     "Starting URL":
#     "misc_metadata":
#     "seen_timestamp":
#     "last_version": [
#         {
#           "Step Screenshot Thumbnail":
#         },
#         ...
#     ],
#     "is_unlocked": false
#   }
# ]}

from django.db.models import Exists, OuterRef

from rest_framework import permissions, response, filters
from django.contrib.auth import get_user_model
from django_filters import rest_framework as dj_filters
from django.db.models import Q
from rest_framework import (
    viewsets,
    mixins,
    status
)
from rest_framework.decorators import action

from apps.core.filters import MultipleSearchFilter
from apps.core.permissions import IsStaffManager
from apps.core.utils import upload_funnel

from apps.funnels.models import (
    Funnel,
    Campaign,
    Page,
    Tag,
)
from apps.funnels.serializers import (
    FunnelFullPageSerializer,
    CampaignSerializer,
    VersionSerializer,
    PageEditSerializer,
    CampaignFileUploadSerializer,
    TagSerializer,
)

User = get_user_model()

class CampaignFilterSet(dj_filters.FilterSet):
    is_unlocked = dj_filters.BooleanFilter()
    tags = dj_filters.CharFilter(field_name='tags__id', lookup_expr='icontains', method='filter_tags')

    def filter_tags(self, queryset, name, value):
        condition = Q()
        values = []
        if isinstance(value, str):
            values.append(value)
        if isinstance(value.split(','), list):
            values = value.split(',')
        for tag in values:
            condition |= Q(tags__id__icontains=tag)
        return queryset.filter(condition)

    class Meta:
        model = Campaign
        fields = (
            'is_unlocked',
            'tags',
        )



class CampaignView(
    viewsets.GenericViewSet,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin
):

    permission_classes = (permissions.IsAuthenticated, )
    queryset = Campaign.objects.all()
    filter_backends = (
        MultipleSearchFilter,
        dj_filters.DjangoFilterBackend,
        filters.OrderingFilter,
    )
    serializer_class = CampaignSerializer
    filterset_class = CampaignFilterSet
    search_fields = (
        'tags__name',
        'name',
        'brand__name',
        'starting_url',
        'domain__url',
        'funnels__url',
        'funnels__country__name',
    )

    ordering_fields = (
        'name',
        'updated_at',
        'brand',
        'starting_url',
        'domain',
        'funnels',
        'funnels__seen',
        'funnels__url',
        'funnels__country__name',
    )
    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            # queryset just for schema generation metadata
            return Campaign.objects.none()
        qs = super().get_queryset()
        subquery = User.objects.filter(id=self.request.user.id, funnels=OuterRef('pk'))
        qs = qs.annotate(is_unlocked=Exists(subquery))
        return qs.distinct()

    @action(
        detail=True,
        methods=['post', ],
        url_path='unlock-campaign',
        permission_classes=[
            permissions.IsAuthenticated,
        ]
    )
    def unlock_campaign(self, request, *args, **kwargs):
        campaign_id = self.kwargs.get('pk', None)
        if not campaign_id:
            return response.Response(status=404, data={'detail': 'Campaign does not exist.'})
        campaign = self.get_object()
        if request.user not in campaign.users.all():
            if not request.user.is_staff:
                if campaign.cost > request.user.settings.credits:
                    return response.Response(status=403, data={'detail': 'Not enough credits to unlock campaign.'})
            if not request.user.is_staff:
                request.user.settings.credits = request.user.settings.credits - campaign.cost
                request.user.settings.save()
            campaign.users.add(request.user)
            campaign.save()
        else:
            return response.Response(status=200, data={'detail': 'Already unlocked campaign.'})
        return response.Response(status=200, data={'detail': 'Successfully unlocked campaign.'})

    @action(
        detail=False,
        methods=['post', ],
        url_path='upload-campaign',
        permission_classes=[
            permissions.IsAuthenticated,
            IsStaffManager
        ]
    )
    def upload_campaign(self, request, *args, **kwargs):
        serializer = CampaignFileUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return response.Response(status=400, data={'detail': f'Error upload campaign. {serializer.errors}'})
        campaign_file = serializer.validated_data["file"]
        try:
            upload_funnel(campaign_file)
        except Exception as e:
            return response.Response(status=400, data={'detail': f'Error upload campaign. {e}'})
        return response.Response(status=200, data={'detail': 'Successfully upload campaign.'})

class FunnelView(
    viewsets.GenericViewSet,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin
):

    permission_classes = (permissions.IsAuthenticated, )
    queryset = Funnel.objects.all()
    serializer_class = FunnelFullPageSerializer

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            # queryset just for schema generation metadata
            return Funnel.objects.none()
        qs = super().get_queryset()
        return qs

    @action(
        detail=True,
        methods=['get', ],
        url_path='download-web-funnel',
        permission_classes=[
            permissions.IsAuthenticated,
            IsStaffManager
        ]
    )
    def download_web_funnel(self, request, *args, **kwargs):

        pk = self.kwargs.get('pk', None)
        web_funnel = Funnel.objects.filter(pk=pk).first()
        if not pk or not web_funnel:
            return response.Response(status=404, data={'detail': 'Web funnel does not exist.'})
        if not web_funnel.archive:
            return response.Response(status=400, data={'detail': 'Web funnel does not exist archive.'})
        return response.Response(
            status=200,
            data={
                'id': f'{web_funnel.id}',
                'archive': f'{web_funnel.archive.url}'
            }
        )



class VersionsView(
    viewsets.GenericViewSet,
    mixins.ListModelMixin,
):
    permission_classes = (permissions.IsAuthenticated, )
    queryset = Campaign.objects.all()
    serializer_class = VersionSerializer

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            # queryset just for schema generation metadata
            return Campaign.objects.none()
        qs = super().get_queryset().filter(id=self.kwargs.get('campaign_pk'))
        if not qs.exists():
            return Campaign.objects.none()
        return qs.first().funnels.all()


class PagesView(
    viewsets.GenericViewSet,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin
):
    permission_classes = (permissions.IsAuthenticated, IsStaffManager)
    queryset = Page.objects.all()
    serializer_class = PageEditSerializer

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            # queryset just for schema generation metadata
            return Page.objects.none()
        qs = super().get_queryset().filter(funnel_id=self.kwargs.get('funnel_pk'))
        if not qs.exists():
            return Page.objects.none()
        return qs

    def get(self, request, *args, **kwargs):
        return self.retrieve(request, *args, **kwargs)

    def put(self, request, *args, **kwargs):
        return self.update(request, *args, **kwargs)

    def delete(self, request, *args, **kwargs):
        return self.destroy(request, *args, **kwargs)


class TagsView(
    viewsets.GenericViewSet,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin
):
    permission_classes = (permissions.IsAuthenticated, )
    queryset = Tag.objects.all()
    serializer_class = TagSerializer

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            # queryset just for schema generation metadata
            return Tag.objects.none()
        qs = super().get_queryset()
        return qs
    def get_permissions(self):
        if self.request.method.lower() in ['put', 'post', 'patch', 'delete']:
            return [permission() for permission in (permissions.IsAuthenticated, IsStaffManager)]
        return [permission() for permission in self.permission_classes]

    def get(self, request, *args, **kwargs):
        return self.retrieve(request, *args, **kwargs)

    def put(self, request, *args, **kwargs):
        return self.update(request, *args, **kwargs)

    def delete(self, request, *args, **kwargs):
        return self.destroy(request, *args, **kwargs)


class TagsCampaignView(
    viewsets.GenericViewSet,
    mixins.ListModelMixin,
    mixins.DestroyModelMixin,
    mixins.CreateModelMixin
):
    permission_classes = (permissions.IsAuthenticated, IsStaffManager)
    queryset = Tag.objects.all()
    serializer_class = TagSerializer

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            # queryset just for schema generation metadata
            return Tag.objects.none()
        print(f'KW :: {self.kwargs}')
        qs = super().get_queryset().filter(campaigns=self.kwargs.get('campaign_pk'))
        if not qs.exists():
            return Tag.objects.none()
        return qs

    def get(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        campaign_pk = kwargs.get('campaign_pk')
        campaign = Campaign.objects.get(pk=campaign_pk)
        campaign.tags.remove(instance)
        return response.Response(status=status.HTTP_204_NO_CONTENT)

    def create(self, request, *args, **kwargs):
        campaign_pk = kwargs.get('campaign_pk')
        campaign = Campaign.objects.get(pk=campaign_pk)
        tag_id = request.data.get('id')
        tag = Tag.objects.get(pk=tag_id)
        campaign.tags.add(tag)

        serializer = self.get_serializer(data=tag.__dict__)
        serializer.is_valid(raise_exception=True)
        headers = self.get_success_headers(serializer)
        return response.Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

