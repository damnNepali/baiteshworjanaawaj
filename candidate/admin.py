from django.contrib import admin

from .models import Candidate, Highlight, Milestone, Suggestion


class HighlightInline(admin.TabularInline):
    model = Highlight
    extra = 0


class MilestoneInline(admin.StackedInline):
    model = Milestone
    extra = 0


@admin.register(Candidate)
class CandidateAdmin(admin.ModelAdmin):
    list_display = ('name_ne', 'name_en', 'position_ne', 'is_active')
    inlines = [HighlightInline, MilestoneInline]


@admin.register(Suggestion)
class SuggestionAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'kind', 'name', 'tole_text', 'short_message', 'is_handled')
    list_filter = ('kind', 'is_handled', 'created_at')
    list_editable = ('is_handled',)
    search_fields = ('message', 'name', 'phone', 'email', 'tole_text')
    readonly_fields = ('candidate', 'kind', 'message', 'name', 'phone', 'email', 'tole_text', 'created_at')

    @admin.display(description='Message')
    def short_message(self, obj):
        return obj.message[:80]

    def has_add_permission(self, request):
        return False
