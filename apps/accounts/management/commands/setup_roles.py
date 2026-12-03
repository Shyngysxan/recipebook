"""
python manage.py setup_roles           – Admin / Editor / User топтарын және 4 демо-қолданушыны жасайды
python manage.py setup_roles --clear   – тек демо-қолданушыларды өшіреді (топтар қалады)
Қайта жүргізсе, қайталанбайды; демо-қолданушылардың құпиясөзі әрдайым төмендегідей қойылады.
"""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.roles import ADMIN, ALL_ROLES, EDITOR, USER

DEMO_USERS = [
    # username,      құпиясөз,       рөл,    email
    ("admin_demo",  "Admin12345!",  ADMIN,  "admin_demo@example.com"),
    ("editor_demo", "Editor12345!", EDITOR, "editor_demo@example.com"),
    ("user_demo",   "User12345!",   USER,   "user_demo@example.com"),
    ("user2_demo",  "User212345!",  USER,   "user2_demo@example.com"),
]


class Command(BaseCommand):
    help = "Рөлдерді (топтарды) және демо-қолданушыларды жасайды"

    def add_arguments(self, parser):
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument("--clear", action="store_true", help="демо-қолданушыларды өшіру")
        mode.add_argument("--groups-only", action="store_true", help="тек рөл топтарын жасау")

    def handle(self, *args, **options):
        User = get_user_model()
        if options["clear"]:
            deleted, _ = User.objects.filter(username__in=[u[0] for u in DEMO_USERS]).delete()
            self.stdout.write(self.style.WARNING(f"Өшірілді: {deleted}"))
            return

        groups = {name: Group.objects.get_or_create(name=name)[0] for name in ALL_ROLES}
        if options["groups_only"]:
            self.stdout.write(self.style.SUCCESS("Дайын: Admin, Editor, User."))
            return
        if settings.RENDER_EXTERNAL_HOSTNAME:
            raise CommandError("Render ортасында тек --groups-only режимін қолданыңыз.")
        for username, password, role, email in DEMO_USERS:
            user, created = User.objects.get_or_create(username=username, defaults={"email": email})
            user.email = email
            user.set_password(password)          # хештеліп сақталады
            user.save()
            user.groups.set([groups[role]])
            self.stdout.write(f"{'жаңа' if created else 'бар '}  {username:12} {role:7} құпиясөз: {password}")
        self.stdout.write(self.style.SUCCESS("Дайын: рөлдер мен 4 демо-қолданушы."))
