import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models.signals import post_save
from django.utils import timezone

from inventory.models import Fixture, Order, OrderEvent, Transaction
from inventory import signals as inventory_signals


class Command(BaseCommand):
    help = "Seed 5-10 orders with withdrawal transactions and audit events."

    def add_arguments(self, parser):
        parser.add_argument("--min-orders", type=int, default=5)
        parser.add_argument("--max-orders", type=int, default=10)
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
        techs = list(User.objects.filter(username__startswith="tech_"))
        if not techs:
            self.stderr.write("No tech users found. Run seed_users first.")
            return

        fixtures = list(Fixture.objects.all())
        if not fixtures:
            self.stderr.write("No fixtures.")
            return

        now = timezone.now()
        number_of_orders = random.randint(opts["min_orders"], opts["max_orders"])

        with transaction.atomic():
            for index in range(number_of_orders):
                creator = random.choice(techs)
                fixture = random.choice(fixtures)

                fixture_links = list(fixture.part_links.select_related("part"))
                if not fixture_links:
                    continue

                asset_tag = f"AT-{random.randint(1000, 9999)}"
                opened_at = now - timedelta(days=random.randint(0, 20))
                is_closed = random.random() < 0.4

                order = Order.objects.create(
                    asset_tag=asset_tag,
                    fixture=fixture,
                    created_by=creator,
                    status="closed" if is_closed else "open",
                    opened_at=opened_at,
                    closed_at=(
                        opened_at + timedelta(hours=random.randint(2, 72))
                        if is_closed else None
                    ),
                    notes=f"Seeded order #{index + 1} on {fixture}.",
                )
                OrderEvent.objects.create(
                    order=order,
                    kind=OrderEvent.Kind.OPENED,
                    user=creator,
                    occurred_on=opened_at,
                )

                number_of_parts = min(random.randint(1, 3), len(fixture_links))
                for link in random.sample(fixture_links, k=number_of_parts):
                    part = link.part
                    quantity = link.quantity_per_fixture
                    stock_before = part.amount_in_stock
                    stock_after = stock_before - quantity
                    if stock_after < 0:
                        continue
                    part.amount_in_stock = stock_after
                    part.save(update_fields=["amount_in_stock"])

                    with_user = random.choice(techs)   # any tech can withdraw
                    with_when = opened_at + timedelta(minutes=random.randint(1, 180))

                    txn = Transaction.objects.create(
                        part=part,
                        user=with_user,
                        amount_received=None,
                        amount_taken=quantity,
                        deposit=False,
                        distributor=None,
                        stock_before=stock_before,
                        stock_after=stock_after,
                        occurred_on=with_when,
                        order=order,
                    )
                    OrderEvent.objects.create(
                        order=order,
                        kind=OrderEvent.Kind.WITHDRAWAL,
                        user=with_user,
                        occurred_on=with_when,
                        transaction=txn,
                    )

                if is_closed:
                    closer = random.choice(techs)   # any tech can close
                    closed_at = order.closed_at
                    order.closed_by = closer
                    order.save(update_fields=["closed_by"])
                    OrderEvent.objects.create(
                        order=order,
                        kind=OrderEvent.Kind.CLOSED,
                        user=closer,
                        occurred_on=closed_at,
                    )

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {number_of_orders} orders "
            f"({Order.objects.filter(status='open').count()} open, "
            f"{Order.objects.filter(status='closed').count()} closed)."
        ))