from django.core.exceptions import PermissionDenied as CorePermissionDenied
from django.http import Http404
from django.utils.translation import gettext_lazy as _

from rest_framework import exceptions, status
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler
from rest_framework_simplejwt.exceptions import InvalidToken
HTTP_422_BUSINESS_LOGIC = 422


class CustomAPIException(APIException):
    code = None
    message = None
    internal = None
    more_info = None

    def __init__(self, message=None, extra_payload={}, **kwargs):
        super().__init__(message, **kwargs)
        detail = {'code': self.__class__.__name__}
        if self.message:
            detail['detail'] = self.message
        if message:  # passed when raising exception
            detail['detail'] = message
        if self.internal:
            detail['internal'] = self.internal
        if self.more_info:
            detail['more_info'] = self.more_info

        detail.update(extra_payload)

        self.detail = detail


class NotAuthenticated(APIException):
    status_code = status.HTTP_401_UNAUTHORIZED
    default_detail = _('Authentication credentials were not provided.')
    default_code = 'Unauthorized'


class BusinessLogicError(CustomAPIException):
    status_code = HTTP_422_BUSINESS_LOGIC
    code = "ETB0000"
    message = "Business logic error"


class PermissionCodeError(CustomAPIException):
    status_code = status.HTTP_403_FORBIDDEN
    code = "ETP0000"
    message = "You are not allowed to perform this action"


def custom_exception_handler(exc, context=None):
    """Custom exception handler for django REST framework.

    Handler wraps ValidationErrors into field `validation_errors` (for field
    errors) and adds `detail` and `code` fields.

    For non field errors `detail` message is:
        "Unfortunately, there are some problems with the data you committed"

    Args:
        exc (Exception): Instance of ``Exception`` (e.g. ValidationError)
        context (dict): context of the Exception

    Return:
        Response: response to the exception

    Example:
        # Non field errors:
        {
          "detail": "Unable to log in with provided credentials.",
          "code": "validation_errors"
        }

        # Field errors:
        {
          "code": "validation_error",
          "validation_errors": [{
              "errors": ["This password is too common.",],
              "field": "password1"
            }],
          "detail": "Unfortunately, there are some problems with the data
          you committed"
        }

    """
    validation_errors = []

    if isinstance(exc, InvalidToken):
        exc = exceptions.NotAuthenticated()
        exc.detail = {
            'code': exc.status_code,
            'status': 'error',
            'error': {
                'error_message': 'Unauthorized'
            }
        }

    if isinstance(exc, CorePermissionDenied):
        exc = exceptions.PermissionDenied()

    if isinstance(exc, Http404):
        exc = exceptions.NotFound()
        exc.detail = {
            'code': 404,
            'status': 'error',
            'error': {
                'error_message': 'Not found'
            }
        }

    if isinstance(exc, exceptions.ValidationError):
        try:
            code = exc.get_codes()[0]
            if not isinstance(code, str):
                code = 'validation_error'
        except KeyError:
            code = 'validation_error'
        detail = _(
            'Unfortunately, there are some problems '
            'with the data you committed'
        )

        if 'non_field_errors' in exc.detail:
            detail = exc.detail['non_field_errors'][0]
            exc.detail.pop('non_field_errors')

        if isinstance(exc.detail, list):
            if isinstance(exc.detail[0], str):
                detail = exc.detail[0]
            else:
                # exc.detail == [{'field': [error]}, {}]
                # wrap each error to described format
                # this branch corresponds to errors on bulk updates
                all_instances_errors = []
                for error_dict in exc.detail:
                    if not error_dict:
                        all_instances_errors.append({})
                        continue
                    error_detail = error_dict.pop('non_field_errors', [detail])
                    error_detail = error_detail[0]
                    validation_errors = []
                    for field, errors in error_dict.items():
                        validation_errors.append({
                            'field': field,
                            'errors': errors
                        })
                    all_instances_errors.append({
                        'detail': error_detail,
                        'code': code,
                        'validation_errors': validation_errors
                    })
                exc.detail = all_instances_errors
                return exception_handler(exc, context)

        if isinstance(exc.detail, dict):
            for field, errors in exc.detail.items():
                validation_errors.append({
                    'field': field,
                    'errors': errors
                })
    elif isinstance(exc, APIException):
        code = exc.default_code
        detail = exc.detail
    else:
        # Unhandled Exceptions (e.g. AssertionError)
        return None
    # Exceptions, inherited from ``CustomAPIException`` already
    # have proper format of details section.
    if hasattr(exc, 'status_code') and exc.status_code == 500:
        exc.detail = {
                'code': 500,
                'status': 'error',
                'error': {
                    'error_message': 'SystemApiError'
                }
            }

    if validation_errors:
        exc.detail.update({
            'validation_errors': validation_errors
        })

    return exception_handler(exc, context)


class ApplicationNotFound(BaseException):
    pass
