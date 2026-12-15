from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils.html import format_html

from representatives.models import RepresentativeResponse

from . import services
from .models import AuditLog, Category, Issue, IssueMedia, IssueUpdate, ModerationFlag, Status, Tole


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name_ne', 'name_en', 'slug', 'icon', 'color', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    search_fields = ('name_ne', 'name_en', 'slug')
    prepopulated_fields = {'slug': ('name_en',)}


@admin.register(Tole)
class ToleAdmin(admin.ModelAdmin):
    list_display = ('name_ne', 'name_en', 'ward', 'latitude', 'longitude')
    list_filter = ('ward',)
    search_fields = ('name_ne', 'name_en')


class MediaInline(admin.TabularInline):
    model = IssueMedia
    extra = 0
    fields = ('file', 'media_type', 'stage', 'caption', 'is_demo')


class UpdateInline(admin.TabularInline):
    model = IssueUpdate
    extra = 0
    fields = ('kind', 'title', 'description', 'status', 'is_public', 'created_at')
    readonly_fields = ('created_at',)


class ResponseInline(admin.TabularInline):
    model = RepresentativeResponse
    extra = 0
    fields = ('representative', 'response', 'expected_timeline')


@admin.register(Issue)
class IssueAdmin(admin.ModelAdmin):
    list_display = ('tracking_code', 'title', 'category', 'status', 'priority', 'ward', 'tole', 'tole_text', 'is_public',
                    'is_demo', 'created_at', 'card_link')
    list_filter = ('status', 'priority', 'category', 'ward', 'tole', 'is_public', 'is_anonymous', 'is_demo', 'created_at')
    search_fields = ('tracking_code', 'title', 'description', 'address', 'tole_text', 'reporter_name', 'reporter_phone')
    autocomplete_fields = ('reporter', 'duplicate_of', 'tole')
    readonly_fields = ('tracking_code', 'slug', 'is_verified', 'created_at', 'updated_at', 'verified_at',
                       'resolved_at', 'closed_at')
    date_hierarchy = 'created_at'
    inlines = [MediaInline, UpdateInline, ResponseInline]
    list_select_related = ('category', 'tole')
    actions = ['verify_selected', 'reject_selected', 'mark_under_review']
    fieldsets = (
        (None, {'fields': ('tracking_code', 'title', 'description', 'category', 'status', 'priority', 'slug')}),
        ('Location', {'fields': ('province', 'district', 'municipality', 'ward', 'tole', 'tole_text', 'address',
                                 'latitude', 'longitude', 'households_affected')}),
        ('Reporter (private)', {'fields': ('reporter', 'reporter_name', 'reporter_phone', 'reporter_email',
                                           'is_anonymous')}),
        ('Visibility & moderation', {'fields': ('is_public', 'is_verified', 'is_demo', 'duplicate_of', 'staff_note')}),
        ('Dates', {'fields': ('created_at', 'updated_at', 'verified_at', 'resolved_at', 'closed_at')}),
    )

    @admin.display(description='Card')
    def card_link(self, obj):
        if obj.is_public and obj.status in ('VERIFIED', 'ACKNOWLEDGED', 'IN_PROGRESS', 'RESOLVED', 'CLOSED'):
            return format_html('<a href="{}" target="_blank">Generate issue card</a>',
                               reverse('dashboard:staff_card', args=[obj.pk]))
        return '—'

    @admin.action(description='Verify selected (publish)')
    def verify_selected(self, request, queryset):
        for issue in queryset.filter(status__in=[Status.SUBMITTED, Status.NEEDS_INFO]):
            services.change_status(issue, Status.VERIFIED, request.user)
        self.message_user(request, 'Selected issues verified.', messages.SUCCESS)

    @admin.action(description='Reject selected')
    def reject_selected(self, request, queryset):
        for issue in queryset.exclude(status=Status.REJECTED):
            services.change_status(issue, Status.REJECTED, request.user, note='Rejected by administrator')
        self.message_user(request, 'Selected issues rejected.', messages.WARNING)

    @admin.action(description='Ask for more information')
    def mark_under_review(self, request, queryset):
        for issue in queryset:
            services.change_status(issue, Status.NEEDS_INFO, request.user, note='Please add more details or photos.')

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        services._audit(request.user, 'admin.saved', obj, f'Changed fields: {", ".join(form.changed_data)}')


@admin.register(IssueMedia)
class IssueMediaAdmin(admin.ModelAdmin):
    list_display = ('issue', 'media_type', 'stage', 'is_demo', 'created_at')
    list_filter = ('media_type', 'stage', 'is_demo')
    search_fields = ('issue__tracking_code', 'caption')
    autocomplete_fields = ('issue',)


@admin.register(IssueUpdate)
class IssueUpdateAdmin(admin.ModelAdmin):
    list_display = ('issue', 'title', 'kind', 'status', 'is_public', 'created_at')
    list_filter = ('kind', 'status', 'is_public')
    search_fields = ('title', 'description', 'issue__tracking_code')
    autocomplete_fields = ('issue',)


@admin.register(ModerationFlag)
class ModerationFlagAdmin(admin.ModelAdmin):
    list_display = ('issue', 'reason', 'status', 'reported_by', 'created_at', 'resolved_at')
    list_filter = ('reason', 'status')
    search_fields = ('issue__tracking_code', 'description')
    autocomplete_fields = ('issue',)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'actor', 'action', 'issue')
    list_filter = ('action',)
    search_fields = ('action', 'detail', 'issue__tracking_code', 'actor__username')
    readonly_fields = ('actor', 'action', 'issue', 'detail', 'created_at')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
