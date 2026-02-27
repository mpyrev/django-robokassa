# coding: utf-8
from django.contrib import admin
from robokassa.models import SuccessNotification


@admin.register(SuccessNotification)
class SuccessNotificationAdmin(admin.ModelAdmin):
    list_display = ('InvId', 'OutSum', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('InvId', 'OutSum')
    readonly_fields = ('InvId', 'OutSum', 'created_at')
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'
