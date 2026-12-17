import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models.signals import post_save
from django.utils import timezone

from inventory.models import (
    Fixture, Part, PartsOnFixture, Transaction,
)
from inventory import signals as inventory_signals


class Command(BaseCommand):
    help = (
        "Link parts to fixtures, set fixture stock counts, "
        "and seed deposit + one-off withdrawal transactions."
    )

    def add_arguments(self, parser):
        parser.add_argument("--seed", type=int, default=42)

    def handle(self, *args, **opts):
        post_save.disconnect(inventory_signals.check_low_stock, sender=Transaction)
        try:
            self._run_seed(opts)
        finally:
            post_save.connect(inventory_signals.check_low_stock, sender=Transaction)

    def _run_seed(self, opts):
        random.seed(opts["seed"])

        User = get_user_model()
        user = (
            User.objects.filter(username="tech_alex").first()
            or User.objects.first()
        )
        if user is None:
            self.stderr.write("No users. Run seed_users first.")
            return

        parts = list(Part.objects.all())
        fixtures = list(Fixture.objects.all())
        if not parts or not fixtures:
            self.stderr.write("Missing parts or fixtures. Run prior seeds.")
            return

        now = timezone.now()

        with transaction.atomic():
            for fixture in fixtures:
                part_count = random.randint(3, min(15, len(parts)))
                for part in random.sample(parts, k=part_count):
                    PartsOnFixture.objects.update_or_create(
                        fixture=fixture,
                        part=part,
                        defaults={
                            "quantity_per_fixture": random.randint(1, 6),
                        },
                    )
                fixture.stock_count = random.randint(1, 12)
                fixture.save(update_fields=["stock_count"])

            for part in parts:
                if random.random() > 0.6:
                    continue

                stock_before = part.amount_in_stock

                for _ in range(random.randint(1, 3)):
                    amount = random.randint(1, 10)
                    part.amount_in_stock += amount
                    Transaction.objects.create(
                        part=part,
                        user=user,
                        amount_received=amount,
                        amount_taken=None,
                        deposit=True,
                        distributor=random.choice(list(part.distributors.all())),
                        stock_before=stock_before,
                        stock_after=part.amount_in_stock,
                        occurred_on=now - timedelta(
                            days=random.randint(0, 60),
                            minutes=random.randint(0, 1440),
                        ),
                    )
                    stock_before = part.amount_in_stock

                for _ in range(random.randint(1, 2)):
                    if part.amount_in_stock <= 0:
                        break
                    amount = random.randint(1, min(5, part.amount_in_stock))
                    part.amount_in_stock -= amount
                    Transaction.objects.create(
                        part=part,
                        user=user,
                        amount_received=None,
                        amount_taken=amount,
                        deposit=False,
                        distributor=None,
                        stock_before=stock_before,
                        stock_after=part.amount_in_stock,
                        occurred_on=now - timedelta(
                            days=random.randint(0, 30),
                            minutes=random.randint(0, 1440),
                        ),
                    )
                    stock_before = part.amount_in_stock

                part.save(update_fields=["amount_in_stock"])

        self.stdout.write(self.style.SUCCESS(
            f"Stock seeded: {PartsOnFixture.objects.count()} links, "
            f"{Transaction.objects.count()} total transactions."
        ))