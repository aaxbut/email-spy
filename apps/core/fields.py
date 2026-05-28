from django import forms
from django.core.validators import MaxValueValidator, MinValueValidator


class RangeWidget(forms.MultiWidget):
    def __init__(self, *args, **kwargs):
        self.widgets = [forms.NumberInput(), forms.NumberInput()]
        super().__init__(self.widgets, *args, **kwargs)

    def decompress(self, value: tuple) -> tuple:
        if value:
            return value
        return '', ''


class RangeField(forms.MultiValueField):
    widget = RangeWidget

    def __init__(self, *args, **kwargs):
        error_messages = {
            "incomplete": "Enter two numbers",
        }
        fields = (
            forms.IntegerField(
                error_messages={
                    "incomplete": "Enter a number between 0 and 23."
                },
                validators=[
                    MinValueValidator(limit_value=0, message="Field cannot be less than 0"),
                    MaxValueValidator(limit_value=23, message="Field cannot be greater than 23")
                ],
            ),
            forms.IntegerField(
                error_messages={
                    "incomplete": "Enter a number between 0 and 23 that is equal or greater than the lower limit."
                },
                validators=[
                    MinValueValidator(limit_value=0, message="Field cannot be less than 0"),
                    MaxValueValidator(limit_value=23, message="Field cannot be greater than 23")
                ],
            )
        )

        super().__init__(
            error_messages=error_messages,
            fields=fields,
            required=False,
            require_all_fields=False,
            **kwargs
        )

    def compress(self, data_list):
        return data_list

    def validate(self, value: tuple) -> None:
        start, end = value
        if start > end:
            raise ValidationError("The second item should be greate than first")

        if start == end:
            raise ValidationError(
                "The first element is start range the second is stop "
                "they should be various"
            )
