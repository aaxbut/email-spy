from drf_yasg import openapi


app_id = openapi.Parameter(
    'app_id',
    openapi.IN_QUERY,
    description="Field filtering by `Application ID`",
    type=openapi.TYPE_STRING,
    required=True
)
segment_id = openapi.Parameter(
    'segment_id',
    openapi.IN_QUERY,
    description="Field filtering by `Segment ID`",
    type=openapi.TYPE_STRING,
    required=True
)
start_date = openapi.Parameter(
    'start_date',
    openapi.IN_QUERY,
    description="Field for filtering by period `start_date`",
    type=openapi.TYPE_STRING,
    format=openapi.FORMAT_DATE
)

end_date = openapi.Parameter(
    'end_date',
    openapi.IN_QUERY,
    description="Field for filtering by period `end_date`",
    type=openapi.TYPE_STRING,
    format=openapi.FORMAT_DATE
)

sent = openapi.Parameter(
    'sent',
    openapi.IN_QUERY,
    description="Field for ordering by `sent`",
    type=openapi.TYPE_STRING,
    format=openapi.FORMAT_DATE
)
