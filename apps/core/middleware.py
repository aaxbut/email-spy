import json
import logging
from copy import deepcopy

from django.http import JsonResponse
from django.utils import timezone
from rest_framework_simplejwt.authentication import JWTAuthentication

from apps.devices.models import Device

logger = logging.getLogger(__name__)


class RequestResponseMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response
        self.count_requests = 0
        self.count_exceptions = 0

    def __call__(self, request):
        self.count_requests += 1
        start_time = timezone.now()
        data = {}
        remote_ip = request.META.get('REMOTE_ADDR')
        remote_port = request.META.get('REMOTE_PORT')
        body = {}
        try:
            body = json.loads(deepcopy(request.body))
        except Exception:
            pass
        response = self.get_response(request)
        duration = timezone.now() - start_time
        data['response_code'] = response.status_code
        data['request_path'] = request.get_full_path()
        data['start_request'] = f"{start_time}"
        data['src'] = f"{remote_ip}:{remote_port}"
        data['body'] = body
        data["params"] = ""
        data['dst'] = f"{request.get_host()}:{request.get_port()}"
        data["duration"] = f"{duration.total_seconds()}"
        data['return_response'] = f"{timezone.now()}"
        logger.warning(data)
        return response

    def process_exception(self, request, exception):
        self.count_exceptions += 1
        logger.error(
            f"Exception : {exception} total exceptions {self.count_exceptions} total requests : {self.count_requests}"
        )


class DeviceIdMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        if request.path.startswith("/internal"):
            return self.get_response(request)

        if request.path.startswith("/favicon.ico"):
            return self.get_response(request)

        if request.path.startswith("/static"):
            return self.get_response(request)

        if request.path.startswith("/api/v1/docs/swagger"):
            return self.get_response(request)

        if request.path.startswith("/api/v1/device/token/refresh"):
            return self.get_response(request)

        if request.path.startswith("/api/v1/device/web-hook"):
            web_hook_key = request.headers.get('authorization')
            if web_hook_key != 'a266aa02-02ab-4af2-a1a6-c653464e9e79':
                return JsonResponse(
                    data={
                        'code': 401,
                        'status': 'error',
                        'error': {
                            'error_message': 'Unauthorized token invalid'
                        }
                    }, status=401, safe=False
                )
            return self.get_response(request)

        if request.path.startswith("/api/v1/device/token"):
            return self.get_response(request)

        if request.path.startswith("/api/v1/device/registration"):
            return self.get_response(request)
        auth = JWTAuthentication()
        try:
            user, *_ = auth.authenticate(request)
            request.user = user
        except Exception as e:
            logger.exception(e)
            return JsonResponse(
                data={
                    'code': 401,
                    'status': 'error',
                    'error': {
                        'error_message': 'Unauthorized token invalid'
                    }
                }, status=401, safe=False
            )

        device_id = request.headers.get('x-host-device-id')
        if not device_id:
            return JsonResponse(
                data={
                    'code': 401,
                    'status': 'error',
                    'error': {
                        'error_message': 'Unauthorized'
                    }
                }, status=401, safe=False
            )

        if not Device.objects.filter(device_id=device_id).exists():
            return JsonResponse(
                data={
                    'code': 401,
                    'status': 'error',
                    'error': {
                        'error_message': 'Unauthorized Device ID invalid'
                    }
                }, status=401, safe=False
            )

        if not Device.objects.filter(device_id=device_id, user=request.user).exists():
            return JsonResponse(
                data={
                    'code': 401,
                    'status': 'error',
                    'error': {
                        'error_message': 'Unauthorized Token not valid for Device ID'
                    }
                }, status=401, safe=False
            )
        request.device = Device.objects.filter(device_id=device_id).first()
        return self.get_response(request)

