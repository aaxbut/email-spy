import logging
from rest_framework.response import Response
from django.contrib import messages
from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
from django.http import HttpResponse, HttpResponseRedirect
from django.views.generic import View
from django.views.generic.edit import BaseFormView
from django import forms
from django.core.validators import FileExtensionValidator
from django.views.generic.base import TemplateResponseMixin
from django.urls import reverse_lazy
from django.template import RequestContext
from apps.core.utils import upload_funnel


__all__ = (
    'internal_server_request',
    'UploadCampaignView',
    'CampaignUploadForm',
    'BackUploadCreativesAllView'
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


# class DownloadCreativesView (View):
#
#     def get(self, request, collector=None, filename=None, **kwargs):
#
#         if not collector:
#             collector = CreativesCollector(level="application", app_id=request.app.id)
#             filename = f"creatives_{request.app.title}.csv"
#
#         creatives = collector.collect()
#
#         response = HttpResponse(content_type='text/csv')
#         response['Content-Disposition'] = f'attachment; filename={filename}'
#         creatives.to_csv(path_or_buf=response, index=False)
#         return response


class UploadCampaignView(BaseFormView):
    form_class = CampaignUploadForm

    def form_valid(self, form):
        campaign_file = form.cleaned_data["campaign_file"]
        context = self.get_context_data(form=form)
        print(f'Testing obj :: {campaign_file}')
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


# class BackUploadCreativesOneAppView(
#         TemplateResponseMixin,
#         UploadCreativesView,
# ):
#     template_name = "creative_upload.html"
#
#     @property
#     def success_url(self):
#         return reverse_lazy(
#             "admin:creative-upload-app",
#             args=(self.kwargs["app_id"],)
#         )
#
#     def get_context_data(self, *args, **kwargs):
#         context = super()\
#             .get_context_data(*args, **kwargs)
#         app_id = self.kwargs["app_id"]
#         context["object_id"] = app_id
#         # if app_id:
#         #     context["app_title"] = Application.objects.get(pk=app_id).title
#         return context
