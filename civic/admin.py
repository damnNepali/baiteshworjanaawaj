from django.contrib import admin
from django.db.models import Sum
from django.utils import timezone

from .models import (BudgetConcern, BudgetSource, EmergencyContact, Expense, HeroVideo, Idea, JobApplication, JobPost,
                     Project, TrainingApplication, TrainingProgram)


@admin.register(HeroVideo)
class HeroVideoAdmin(admin.ModelAdmin):
    list_display = ('title', 'video', 'facebook_url', 'is_active', 'updated_at')
    list_editable = ('is_active',)


@admin.register(EmergencyContact)
class EmergencyContactAdmin(admin.ModelAdmin):
    list_display = ('name_ne', 'kind', 'person_ne', 'place_ne', 'phone', 'is_24h', 'verified_on', 'order', 'is_active')
    list_editable = ('phone', 'is_24h', 'order', 'is_active')
    list_filter = ('kind', 'is_active', 'is_24h', 'is_national')
    search_fields = ('name_ne', 'name_en', 'person_ne', 'place_ne', 'phone')
    actions = ['mark_verified_today']

    @admin.action(description='Mark selected numbers as verified today')
    def mark_verified_today(self, request, queryset):
        queryset.update(verified_on=timezone.localdate())


class JobApplicationInline(admin.TabularInline):
    model = JobApplication
    extra = 0
    fields = ('name', 'phone', 'email', 'tole_text', 'education', 'cv', 'status', 'created_at')
    readonly_fields = ('name', 'phone', 'email', 'tole_text', 'education', 'cv', 'created_at')


@admin.register(JobPost)
class JobPostAdmin(admin.ModelAdmin):
    list_display = ('title_ne', 'kind', 'organization', 'deadline', 'apply_mode', 'n_applications', 'is_active', 'is_demo')
    list_filter = ('kind', 'apply_mode', 'is_active', 'is_demo')
    search_fields = ('title_ne', 'title_en', 'organization', 'place')
    inlines = [JobApplicationInline]

    @admin.display(description='Applications')
    def n_applications(self, obj):
        return obj.applications.count()


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'name', 'phone', 'job', 'education', 'status')
    list_filter = ('status', 'job')
    list_editable = ('status',)
    search_fields = ('name', 'phone', 'email', 'tole_text')


class TrainingApplicationInline(admin.TabularInline):
    model = TrainingApplication
    extra = 0
    fields = ('name', 'phone', 'level', 'institution', 'preferred_time', 'device', 'status', 'placed_at')
    readonly_fields = ('name', 'phone', 'level', 'institution', 'preferred_time', 'device')


@admin.register(TrainingProgram)
class TrainingProgramAdmin(admin.ModelAdmin):
    list_display = ('title_ne', 'track', 'starts_on', 'seats', 'n_applications', 'is_open', 'order')
    list_editable = ('is_open', 'order')
    list_filter = ('track', 'mode', 'is_open')
    inlines = [TrainingApplicationInline]

    @admin.display(description='Applications')
    def n_applications(self, obj):
        return obj.applications.count()


@admin.register(TrainingApplication)
class TrainingApplicationAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'name', 'phone', 'program', 'level', 'institution', 'preferred_time', 'status')
    list_filter = ('status', 'program', 'level', 'preferred_time', 'device')
    list_editable = ('status',)
    search_fields = ('name', 'phone', 'institution', 'tole_text')


@admin.register(BudgetSource)
class BudgetSourceAdmin(admin.ModelAdmin):
    list_display = ('fiscal_year', 'level', 'title_ne', 'amount', 'received_on', 'is_demo')
    list_filter = ('fiscal_year', 'level', 'is_demo')
    search_fields = ('title_ne', 'title_en', 'note')


class ExpenseInline(admin.TabularInline):
    model = Expense
    extra = 1


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('title_ne', 'fiscal_year', 'place', 'allocated_amount', 'spent_display', 'contractor', 'deadline',
                    'status', 'progress', 'is_public')
    list_filter = ('fiscal_year', 'status', 'method', 'is_public', 'is_demo')
    list_editable = ('status', 'progress', 'is_public')
    search_fields = ('title_ne', 'title_en', 'place', 'contractor')
    inlines = [ExpenseInline]

    @admin.display(description='Spent')
    def spent_display(self, obj):
        return obj.expenses.aggregate(s=Sum('amount'))['s'] or 0


@admin.register(BudgetConcern)
class BudgetConcernAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'kind', 'project', 'short_message', 'name', 'phone', 'status')
    list_filter = ('status', 'kind')
    list_editable = ('status',)
    search_fields = ('message', 'name', 'phone', 'response')
    readonly_fields = ('project', 'kind', 'message', 'evidence', 'name', 'phone', 'created_at', 'answered_at')
    fields = readonly_fields[:6] + ('status', 'response', 'created_at', 'answered_at')

    @admin.display(description='Message')
    def short_message(self, obj):
        return obj.message[:80]


@admin.register(Idea)
class IdeaAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'title', 'topic', 'name', 'tole_text', 'supporters', 'status')
    list_filter = ('status', 'topic', 'is_demo')
    list_editable = ('status',)
    search_fields = ('title', 'body', 'name', 'tole_text')
    readonly_fields = ('supporters', 'created_at')
    actions = ['publish']

    @admin.action(description='Publish selected ideas')
    def publish(self, request, queryset):
        queryset.filter(status=Idea.Status.PENDING).update(status=Idea.Status.PUBLISHED)
