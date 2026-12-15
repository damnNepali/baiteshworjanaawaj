from django.contrib import admin

from .models import Representative, RepresentativeResponse


@admin.register(Representative)
class RepresentativeAdmin(admin.ModelAdmin):
    list_display = ('name', 'position', 'organization', 'verified', 'created_at')
    list_filter = ('verified', 'organization')
    search_fields = ('name', 'position', 'organization', 'user__username')
    autocomplete_fields = ('user',)
    actions = ['verify', 'unverify']

    @admin.action(description='Mark selected as verified')
    def verify(self, request, queryset):
        queryset.update(verified=True)

    @admin.action(description='Remove verification')
    def unverify(self, request, queryset):
        queryset.update(verified=False)


@admin.register(RepresentativeResponse)
class RepresentativeResponseAdmin(admin.ModelAdmin):
    list_display = ('issue', 'representative', 'expected_timeline', 'created_at')
    list_filter = ('representative', 'created_at')
    search_fields = ('issue__title', 'issue__tracking_code', 'response')
    autocomplete_fields = ('issue', 'representative')
    readonly_fields = ('created_at', 'updated_at')
