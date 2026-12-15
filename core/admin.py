from django.contrib import admin

from .models import FAQ, ContactMessage, SiteSetting


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ('question_ne', 'question_en', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    search_fields = ('question_ne', 'question_en')


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('subject', 'name', 'email', 'phone', 'is_handled', 'created_at')
    list_filter = ('is_handled', 'created_at')
    search_fields = ('subject', 'name', 'email', 'message')
    readonly_fields = ('name', 'email', 'phone', 'subject', 'message', 'created_at')


@admin.register(SiteSetting)
class SiteSettingAdmin(admin.ModelAdmin):
    list_display = ('key', 'value', 'note')
    search_fields = ('key', 'value')
