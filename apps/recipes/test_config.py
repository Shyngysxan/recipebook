"""
Неделя 14: конфигурация окружения, PostgreSQL, секреты вне Git, фото и админ-панель.
Запуск:  python manage.py test apps.recipes.test_config
(для тестов нужна роль PostgreSQL с правом CREATEDB: Django создаёт временную базу test_<имя>)
"""
import tempfile

from django.conf import settings
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Category, Recipe

User = get_user_model()
REQUIRED_KEYS = ["SECRET_KEY", "DEBUG", "ALLOWED_HOSTS", "DB_NAME", "DB_USER", "DB_PASSWORD", "DB_HOST", "DB_PORT"]


class EnvironmentConfigTests(TestCase):
    def read(self, relative):
        return (settings.BASE_DIR / relative).read_text(encoding="utf-8")

    def test_project_uses_postgresql(self):
        self.assertEqual(connection.vendor, "postgresql")

    def test_env_example_has_all_keys_without_real_secrets(self):
        text = self.read(".env.example")
        values = dict(line.split("=", 1) for line in text.splitlines() if line and not line.startswith("#") and "=" in line)
        for key in REQUIRED_KEYS:
            self.assertIn(key, values, f"{key} отсутствует в .env.example")
        self.assertEqual(values["SECRET_KEY"], "change-me")
        self.assertEqual(values["DB_PASSWORD"], "change-me")

    def test_gitignore_hides_secrets_and_uploads(self):
        lines = {line.strip() for line in self.read(".gitignore").splitlines()}
        for pattern in (".env", "media/", ".venv/"):
            self.assertIn(pattern, lines)
        self.assertIn("!.env.example", lines)

    def test_settings_do_not_hardcode_secrets(self):
        source = self.read("recipebook/settings.py")
        self.assertNotIn("django-insecure", source)
        for name in ("SECRET_KEY", "DB_PASSWORD", "ALLOWED_HOSTS"):
            self.assertIn(name, source)
        self.assertIn("os.environ", source)

    def test_secret_key_is_loaded(self):
        self.assertTrue(settings.SECRET_KEY)
        self.assertNotEqual(settings.SECRET_KEY, "change-me")


class AdminAndPhotoTests(TestCase):
    def test_admin_login_uses_recipebook_theme(self):
        resp = self.client.get(reverse("admin:login"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "recipebook_admin/admin.css")      # шаблон подменён (apps.recipes выше django.contrib.admin)

    def test_admin_changelist_shows_emoji_or_photo(self):
        category = Category.objects.create(name="Ыстық тағамдар", icon="🍖")
        plain = Recipe.objects.create(title="Плов", ingredients="күріш", instructions="пісіру", cooking_time=60, category=category)
        model_admin = admin.site._registry[Recipe]
        self.assertIn("🍖", str(model_admin.thumb(plain)))
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            photo = Recipe.objects.create(
                title="Бешбармақ", ingredients="ет", instructions="пісіру", cooking_time=90, category=category,
                image=SimpleUploadedFile("beshbarmak.png", b"fake-image-bytes", content_type="image/png"))
            self.assertIn("/media/recipes/", str(model_admin.thumb(photo)))

    def test_superuser_can_open_recipe_admin(self):
        User.objects.create_superuser("boss", "boss@example.com", "Pass#12345678")
        self.client.login(username="boss", password="Pass#12345678")
        for name in ("admin:index", "admin:recipes_recipe_changelist", "admin:recipes_recipe_add"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
