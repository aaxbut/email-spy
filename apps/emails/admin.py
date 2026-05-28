from django.contrib import admin
from django.utils.safestring import mark_safe
from apps.core.admin import admin_site

from apps.emails.models import Thread, Email, EmailMetadata


class EmailInline(admin.StackedInline):
    model = Email
    extra = 1
    filter_horizontal = ('labels', )
    show_change_link = True

class EmailMetadataInline(admin.StackedInline):
    model = EmailMetadata
    extra = 1
    show_change_link = True


class ThreadAdmin(admin.ModelAdmin):
    list_display = (
        'thread_id',
        'email_count'
    )
    inlines = [EmailInline]

    def email_count(self, obj):
        return obj.email_set.count()


class EmailAdmin(admin.ModelAdmin):
    inlines = [EmailMetadataInline]
    search_fields = [
        "labels__name"
    ]
    list_display = (
        'email_id',
        'sent_from',
    )
    filter_horizontal = ('labels', )
    list_filter = ("labels__name", "thread")
    list_display_links = (
        'email_id',
        'sent_from',
    )


class EmailMetadataAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'subject',
    )
    list_display_links = (
        'subject',
    )
    readonly_fields = ["message_body"]

    @admin.display(description="Message body")
    def message_body(self, obj):
        return mark_safe(obj.email_body)


admin_site.register(EmailMetadata, EmailMetadataAdmin)
admin_site.register(Email, EmailAdmin)
admin_site.register(Thread, ThreadAdmin)
