import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction


class Command(BaseCommand):
    help = "Creates the first administrator from environment variables. Never resets a password."

    def handle(self, *args, **options):
        username = os.environ.get("RECIPEBOOK_ADMIN_USERNAME")
        password = os.environ.get("RECIPEBOOK_ADMIN_PASSWORD")
        if not username or not password:
            raise CommandError("Set both RECIPEBOOK_ADMIN_USERNAME and RECIPEBOOK_ADMIN_PASSWORD.")

        users = get_user_model().objects
        existing = users.filter(username=username).first()
        if existing:
            if not (existing.is_superuser and existing.is_staff and existing.is_active):
                raise CommandError("The requested username belongs to an existing non-admin account.")
            return

        try:
            with transaction.atomic():
                user = users.model(username=username, is_superuser=True, is_staff=True)
                user.full_clean(exclude=["password"])
                validate_password(password, user)
                users.create_superuser(username=username, password=password)
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from None
        except IntegrityError:
            # Overlapping starts may race to create the same username.
            if not users.filter(username=username, is_superuser=True, is_staff=True, is_active=True).exists():
                raise CommandError("The administrator username could not be created.") from None
        self.stdout.write(self.style.SUCCESS("Administrator is ready."))
