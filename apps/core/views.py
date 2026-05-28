import logging

from django import forms
from django.contrib import messages
from django.core.validators import FileExtensionValidator
from django.http import HttpResponseRedirect
from django.urls import reverse_lazy
from django.views.generic.base import TemplateResponseMixin
from django.views.generic.edit import BaseFormView
from rest_framework.response import Response

from apps.core.utils import upload_funnel

__all__ = (
    'BackUploadCreativesAllView',
    'CampaignUploadForm',
    'UploadCampaignView',
    'internal_server_request'
)


# HTTP Error 500
def internal_server_request(request):
    return Response(
        {
            "code": 500,
        },
        status=500,
        content_type='application/json'
    )


logger = logging.getLogger(__name__)


class CampaignUploadForm(forms.Form):
    campaign_file = forms.FileField(
        validators=[
            FileExtensionValidator(allowed_extensions=['zip'])
        ],
    )


class UploadCampaignView(BaseFormView):
    form_class = CampaignUploadForm

    def form_valid(self, form):
        campaign_file = form.cleaned_data["campaign_file"]
        context = self.get_context_data(form=form)
        upload_funnel(campaign_file.file)
        return HttpResponseRedirect(self.get_success_url())

    def post(self, request, *args, **kwargs):
        try:
            return super().post(request, *args, **kwargs)
        except Exception as e:
            messages.error(request, str(e))
            return HttpResponseRedirect(self.request.path_info)


class BackUploadCreativesAllView(
        TemplateResponseMixin,
        UploadCampaignView,
):
    template_name = "upload_campaign.html"
    success_url = reverse_lazy("admin:upload-campaign")

