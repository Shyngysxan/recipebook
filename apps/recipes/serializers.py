"""
7–13 апта: DRF сериализаторлары және валидация ережелері.
Модельдер: Category, Cuisine, Recipe, Review (Recipe -> Category / Cuisine / User, Review -> Recipe).
"""
from django.db.models import Avg
from rest_framework import serializers

from .models import Category, Cuisine, Recipe, Review

# ---------------- Валидация ережелерінің шектері (13-апта) ----------------
COOKING_TIME_MIN, COOKING_TIME_MAX = 1, 1440      # минут (1 тәулікке дейін)
SERVINGS_MIN, SERVINGS_MAX = 1, 50
COMMENT_MAX_LENGTH = 1000


def clean_name(value, model, instance=None):
    """Санат / асхана атауы: кемінде 2 таңба және регистрге қарамай бірегей (кириллица үшін де)."""
    value = value.strip()
    if len(value) < 2:
        raise serializers.ValidationError("Атау кемінде 2 таңбадан тұруы керек.")
    existing = model.objects.all()
    if instance is not None:
        existing = existing.exclude(pk=instance.pk)
    if any(name.lower() == value.lower() for name in existing.values_list("name", flat=True)):
        raise serializers.ValidationError("Мұндай атау бұрын бар.")
    return value


# ---------------- Category / Cuisine ----------------
class CategorySerializer(serializers.ModelSerializer):
    recipes_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = "__all__"

    def get_recipes_count(self, obj):
        return obj.recipes.count()

    def validate_name(self, value):
        return clean_name(value, Category, self.instance)


class CuisineSerializer(serializers.ModelSerializer):
    recipes_count = serializers.SerializerMethodField()

    class Meta:
        model = Cuisine
        fields = "__all__"

    def get_recipes_count(self, obj):
        return obj.recipes.count()

    def validate_name(self, value):
        return clean_name(value, Cuisine, self.instance)


class CategoryShortSerializer(serializers.ModelSerializer):
    """Рецепттің ішінде көрсетуге арналған қысқа нұсқа."""

    class Meta:
        model = Category
        fields = ["id", "name", "icon"]


class CuisineShortSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cuisine
        fields = ["id", "name"]


# ---------------- Review ----------------
class ReviewSerializer(serializers.ModelSerializer):
    recipe_title = serializers.CharField(source="recipe.title", read_only=True)

    class Meta:
        model = Review
        fields = "__all__"
        read_only_fields = ["id", "created_at"]
    # rating (1–5) және recipe (бар id) тексерулерін модель мен ModelSerializer өзі жасайды

    def validate_author_name(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Аты кемінде 2 таңбадан тұруы керек.")
        return value

    def validate_comment(self, value):
        if len(value) > COMMENT_MAX_LENGTH:
            raise serializers.ValidationError(f"Пікір {COMMENT_MAX_LENGTH} таңбадан аспауы керек.")
        return value


# ---------------- Recipe ----------------
class RecipeSerializer(serializers.ModelSerializer):
    """
    Жазу кезінде:  "category": 2, "cuisine": 1   (ForeignKey id-лері)
    Оқу кезінде:   category_name, category_detail, cuisine_detail, average_rating, reviews_count
    """
    category_name = serializers.SerializerMethodField(read_only=True)
    cuisine_name = serializers.SerializerMethodField(read_only=True)
    category_detail = CategoryShortSerializer(source="category", read_only=True)
    cuisine_detail = CuisineShortSerializer(source="cuisine", read_only=True)
    average_rating = serializers.SerializerMethodField(read_only=True)
    reviews_count = serializers.SerializerMethodField(read_only=True)
    author_username = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Recipe
        fields = "__all__"
        # 11–12 апта: author-ды клиент жібермейді, сервер токен бойынша өзі қояды
        # 14 апта: фото тек админкадан жүктеледі, API оны тек оқуға береді
        read_only_fields = ["id", "created_at", "author", "image"]

    def get_category_name(self, obj):
        return obj.category.name if obj.category else None

    def get_cuisine_name(self, obj):
        return obj.cuisine.name if obj.cuisine else None

    def get_author_username(self, obj):
        return obj.author.username if obj.author else None

    def get_average_rating(self, obj):
        avg = obj.reviews.aggregate(a=Avg("rating"))["a"]
        return round(avg, 1) if avg is not None else None

    def get_reviews_count(self, obj):
        return obj.reviews.count()

    def validate_title(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Рецепт атауы кемінде 2 таңбадан тұруы керек.")
        if value.isdigit():
            raise serializers.ValidationError("Рецепт атауы тек саннан тұра алмайды.")
        return value

    def validate_cooking_time(self, value):
        if not COOKING_TIME_MIN <= value <= COOKING_TIME_MAX:
            raise serializers.ValidationError(
                f"Дайындау уақыты {COOKING_TIME_MIN} минуттан {COOKING_TIME_MAX} минутқа дейін болуы керек.")
        return value

    def validate_servings(self, value):
        if not SERVINGS_MIN <= value <= SERVINGS_MAX:
            raise serializers.ValidationError(
                f"Порция саны {SERVINGS_MIN} мен {SERVINGS_MAX} аралығында болуы керек.")
        return value


class RecipeDetailSerializer(RecipeSerializer):
    """Бір рецептті ашқанда – пікірлер тізімі де қосылады."""
    reviews = ReviewSerializer(many=True, read_only=True)
