"""
Админ-панель Recipebook.  Дизайны: templates/admin/base_site.html + static/recipebook_admin/admin.css
Фото рецепттер осында ғана жүктеледі (Recipe.image).
"""
from django.contrib import admin
from django.utils.html import format_html

from .models import Category, Cuisine, Favorite, Recipe, Review

admin.site.site_header = "Recipebook"
admin.site.site_title = "Recipebook · басқару"
admin.site.index_title = "Басқару панелі"


class ReviewInline(admin.TabularInline):
    model = Review
    extra = 0
    fields = ("author_name", "rating", "comment")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("icon", "name", "recipes_count")
    list_display_links = ("name",)
    search_fields = ("name",)

    @admin.display(description="Рецепттер")
    def recipes_count(self, obj):
        return obj.recipes.count()


@admin.register(Cuisine)
class CuisineAdmin(admin.ModelAdmin):
    list_display = ("name", "recipes_count")
    search_fields = ("name",)

    @admin.display(description="Рецепттер")
    def recipes_count(self, obj):
        return obj.recipes.count()


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ("thumb", "title", "category", "cuisine", "difficulty", "cooking_time", "author", "created_at")
    list_display_links = ("thumb", "title")
    list_filter = ("category", "cuisine", "difficulty")
    search_fields = ("title", "description", "ingredients")
    list_select_related = ("category", "cuisine", "author")
    date_hierarchy = "created_at"
    readonly_fields = ("image_preview", "created_at")
    inlines = [ReviewInline]
    fieldsets = (
        ("Негізгі", {"fields": ("title", "description", ("category", "cuisine"), "author")}),
        ("Фото", {"fields": ("image", "image_preview"), "description": "Суретті осы жерден жүктеңіз (JPG, PNG, WEBP)."}),
        ("Дайындалуы", {"fields": ("ingredients", "instructions", ("cooking_time", "servings", "difficulty"))}),
        ("Қызметтік", {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    @admin.display(description="Фото")
    def thumb(self, obj):
        if obj.image:
            return format_html('<img src="{}" class="rb-thumb" alt="">', obj.image.url)
        icon = obj.category.icon if obj.category_id and obj.category.icon else "🍽️"
        return format_html('<span class="rb-thumb rb-thumb-emoji">{}</span>', icon)

    @admin.display(description="Қарап шығу")
    def image_preview(self, obj):
        if obj and obj.image:
            return format_html('<img src="{}" class="rb-preview" alt="">', obj.image.url)
        return "Сурет әлі жүктелмеген"


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("recipe", "author_name", "rating", "created_at")
    list_filter = ("rating",)
    search_fields = ("author_name", "comment", "recipe__title")
    list_select_related = ("recipe",)


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ("user", "recipe", "created_at")
    list_filter = ("user",)
    search_fields = ("recipe__title", "user__username")
    list_select_related = ("user", "recipe")
