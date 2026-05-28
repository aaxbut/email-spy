from drf_yasg.inspectors import SwaggerAutoSchema


class SwaggerAutoSchemaExtended(SwaggerAutoSchema):

    def get_view_serializer(self):
        body_override = super().get_view_serializer()
        return body_override

    def get_response_schemas(self, serializer):
        return super().get_response_schemas(serializer)

