from django.contrib import admin

from .models import Argument, Comment, Topic


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ('title', 'is_published', 'is_open', 'is_pinned', 'created_at')
    list_editable = ('is_published', 'is_open', 'is_pinned')
    prepopulated_fields = {'slug': ('title',)}


class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0
    fields = ('name', 'body', 'reports', 'is_hidden', 'created_at')
    readonly_fields = ('created_at',)


@admin.register(Argument)
class ArgumentAdmin(admin.ModelAdmin):
    list_display = ('short', 'topic', 'side', 'name', 'likes', 'reports', 'is_hidden', 'created_at')
    list_filter = ('topic', 'side', 'is_hidden')
    list_editable = ('is_hidden',)
    search_fields = ('body', 'name')
    readonly_fields = ('likes', 'reports', 'ip_hash', 'created_at')
    inlines = [CommentInline]
    actions = ['hide', 'unhide']

    @admin.display(description='Argument')
    def short(self, obj):
        return obj.body[:80]

    @admin.action(description='Hide selected')
    def hide(self, request, qs):
        qs.update(is_hidden=True)

    @admin.action(description='Show selected')
    def unhide(self, request, qs):
        qs.update(is_hidden=False, reports=0)


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('body', 'argument', 'name', 'reports', 'is_hidden', 'created_at')
    list_filter = ('is_hidden',)
    list_editable = ('is_hidden',)
    search_fields = ('body', 'name')
