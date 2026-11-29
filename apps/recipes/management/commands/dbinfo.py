"""python manage.py dbinfo — қолданылып жатқан дерекқор мен баптауларды көрсетеді (құпиясөзсіз)."""
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection

from apps.recipes.models import Category, Cuisine, Recipe, Review


class Command(BaseCommand):
    help = "Показывает, с какой БД работает проект, и ключевые настройки окружения (без секретов)."

    def handle(self, *args, **options):
        db = settings.DATABASES["default"]
        if connection.vendor == "postgresql":
            with connection.cursor() as cursor:
                cursor.execute("SELECT version()")
                version = cursor.fetchone()[0]
        else:
            version = "-"
        rows = [
            ("СУБД (vendor)", connection.vendor),
            ("Версия сервера", version),
            ("База данных", db.get("NAME")),
            ("Пользователь", db.get("USER") or "-"),
            ("Хост:порт", f"{db.get('HOST') or '-'}:{db.get('PORT') or '-'}"),
            ("DEBUG", settings.DEBUG),
            ("ALLOWED_HOSTS", ", ".join(settings.ALLOWED_HOSTS) or "-"),
            ("SECRET_KEY задан", "да" if settings.SECRET_KEY else "нет"),
            ("Рецептов / категорий / кухонь / отзывов",
             f"{Recipe.objects.count()} / {Category.objects.count()} / {Cuisine.objects.count()} / {Review.objects.count()}"),
        ]
        width = max(len(name) for name, _ in rows)
        for name, value in rows:
            self.stdout.write(f"{name.ljust(width)} : {value}")
