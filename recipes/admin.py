from django.contrib import admin

from .models import Category, Comment, CommentReaction, Recipe, RecipeIngredient, RecipeStep


def superuser_admin_permission(request):
    return request.user.is_active and request.user.is_superuser


admin.site.has_permission = superuser_admin_permission
admin.site.site_header = "Кулинарная книга"
admin.site.site_title = "Админка"
admin.site.index_title = "Управление рецептами"


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "author", "is_published", "created_at")
    list_filter = ("is_published", "category", "difficulty")
    search_fields = ("title", "description", "ingredient_items__text", "step_items__text")
    prepopulated_fields = {"slug": ("title",)}
    inlines = []


class RecipeIngredientInline(admin.TabularInline):
    model = RecipeIngredient
    extra = 1
    fields = ("position", "text")
    ordering = ("position",)


class RecipeStepInline(admin.TabularInline):
    model = RecipeStep
    extra = 1
    fields = ("position", "text")
    ordering = ("position",)


RecipeAdmin.inlines = [RecipeIngredientInline, RecipeStepInline]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("display_author", "recipe", "short_text", "created_at")
    list_filter = ("created_at", "recipe")
    search_fields = ("text", "author__username", "recipe__title")

    def short_text(self, obj):
        return obj.text[:80]

    short_text.short_description = "Комментарий"


@admin.register(CommentReaction)
class CommentReactionAdmin(admin.ModelAdmin):
    list_display = ("comment", "user", "session_key", "value", "updated_at")
    list_filter = ("value", "updated_at")
    search_fields = ("comment__text", "user__username", "session_key")
