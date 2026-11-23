from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .roles import USER, get_roles

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, min_length=8, style={"input_type": "password"})

    class Meta:
        model = User
        fields = ["id", "username", "email", "password"]

    def validate_username(self, value):
        value = value.strip()
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("Бұл username бос емес.")
        return value

    def validate_email(self, value):
        value = value.strip()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Бұл email бұрын тіркелген.")
        return value

    def validate_password(self, value):
        try:
            validate_password(value)          # Django-ның құпиясөз ережелері (тым қарапайым / тек сан емес, т.б.)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages))
        return value

    def create(self, validated_data):
        # create_user құпиясөзді хештейді; дерекқорда ашық мәтін сақталмайды
        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=validated_data["password"],
        )
        group, _ = Group.objects.get_or_create(name=USER)     # 12-апта: жаңа қолданушы әдепкіде User рөлін алады
        user.groups.add(group)
        return user


class MeSerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()
    recipes_count = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "email", "roles", "date_joined", "recipes_count"]

    def get_roles(self, obj):
        return get_roles(obj)

    def get_recipes_count(self, obj):
        return obj.recipes.count()            # Recipe.author related_name="recipes"


class RoleTokenObtainPairSerializer(TokenObtainPairSerializer):
    """12-апта: JWT ішіне username және рөлдерді қосады (11-аптаның token/ жауабы өзгермейді: access + refresh)."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["username"] = user.username
        token["roles"] = get_roles(user)
        return token
