from django.contrib import admin
from .models import Blog, BlogReaction, Comment, CommentReaction, Tag


class BlogAdmin(admin.ModelAdmin):
    list_display = ["id", "title", "content", "date"]
    fields = ["title", "content", "image", "tags"]

    def save_model(self, request, obj, form, change):
        obj.user = request.user
        super().save_model(request, obj, form, change)


class TagAdmin(admin.ModelAdmin):
    list_display = ["id", "name"]
    fields = ["name"]


class CommentAdmin(admin.ModelAdmin):
    list_display = ["id", "blog", "parent", "author_name", "short_content", "created_at"]
    list_filter = ["blog", "created_at"]
    search_fields = ["author_name", "content"]
    ordering = ["-created_at"]

    def short_content(self, obj):
        return obj.content[:60]

    short_content.short_description = "Content"


class BlogReactionAdmin(admin.ModelAdmin):
    list_display = ["id", "blog", "value", "created_at"]
    list_filter = ["blog", "value"]


class CommentReactionAdmin(admin.ModelAdmin):
    list_display = ["id", "comment", "value", "created_at"]
    list_filter = ["value"]


admin.site.register(Blog, BlogAdmin)
admin.site.register(Tag, TagAdmin)
admin.site.register(Comment, CommentAdmin)
admin.site.register(BlogReaction, BlogReactionAdmin)
admin.site.register(CommentReaction, CommentReactionAdmin)
