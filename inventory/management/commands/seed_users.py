from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from inventory.models import UserProfile

USERS = [
    # username,       password,    is_staff, is_superuser, manager, display name
    ("admin",         "683400",    True,     True,         True,    "Admin User"),
    ("manager",       "manager",   True,     False,        True,    "Morgan Manager"),
    ("tech_alex",     "alex",      False,    False,        False,   "Alex Technician"),
    ("tech_jordan",   "jordan",    False,    False,        False,   "Jordan Technician"),
    ("tech_sam",      "sam",       False,    False,        False,   "Sam Technician"),
]


class Command(BaseCommand):
    help = "Seed 5 users (1 admin, 1 manager, 3 techs) with UserProfile."

    def handle(self, *args, **opts):
        User = get_user_model()
        for (username, password, is_staff, is_superuser,
             manager, display_name) in USERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": f"{username}@example.com",
                    "is_staff": is_staff,
                    "is_superuser": is_superuser,
                },
            )
            # Always (re)set the password — so reruns don't lock you out
            user.set_password(password)
            user.save()
            UserProfile.objects.update_or_create(
                user=user,
                defaults={
                    "manager": manager,
                    "name": display_name,
                    "bio": f"Seeded {display_name}.",
                },
            )
        self.stdout.write(
            self.style.SUCCESS(f"Seeded {len(USERS)} users.")
        )