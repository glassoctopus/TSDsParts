from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db.models.signals import post_save

from inventory.models import (
    Brand, Distributor, Fixture, Order, Part, PartsOnFixture,
    Transaction, UserProfile,
)
from inventory import signals as inventory_signals


SEED_USERNAMES = ["admin", "manager", "tech_alex", "tech_jordan", "tech_sam"]


class Command(BaseCommand):
    help = "Run all seed commands in dependency order."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true")
        parser.add_argument("--seed", type=int, default=42)
        parser.add_argument("--parts", type=int, default=250)

    def handle(self, *args, **opts):
        post_save.disconnect(inventory_signals.check_low_stock, sender=Transaction)
        try:
            self._run_seed(opts)
        finally:
            post_save.connect(inventory_signals.check_low_stock, sender=Transaction)

    def _run_seed(self, opts):
        if opts["reset"]:
            self.stdout.write("Resetting seeded data...")
            Transaction.objects.all().delete()
            Order.objects.all().delete()
            PartsOnFixture.objects.all().delete()
            Part.objects.all().delete()
            Fixture.objects.all().delete()
            Brand.objects.all().delete()
            Distributor.objects.all().delete()
            UserProfile.objects.all().delete()
            get_user_model().objects.filter(
                username__in=SEED_USERNAMES
            ).delete()

        steps = [
            ("seed_users", {}),
            ("seed_distributors", {}),
            ("seed_catalog", {}),
            ("seed_parts", {"parts": opts["parts"], "seed": opts["seed"]}),
            ("seed_stock", {"seed": opts["seed"]}),
            ("seed_orders", {"seed": opts["seed"]}),
        ]

        for command_name, kwargs in steps:
            self.stdout.write(f"\n▶ {command_name}")
            call_command(command_name, **kwargs)

        self.stdout.write(self.style.SUCCESS("\nAll seed steps complete."))