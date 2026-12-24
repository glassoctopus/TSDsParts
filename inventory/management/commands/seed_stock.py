import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models.signals import post_save
from django.utils import timezone

from inventory.models import (
    Brand, Fixture, Part, PartsOnFixture, Transaction, Distributor,
)
from inventory import signals as inventory_signals


# How many distinct parts a fixture carries, by brand — heavy movers vs simple lights.
BRAND_PART_COUNTS = {
    "Ayrton":   (30, 50),
    "Robe":     (25, 45),
    "GLP":      (20, 40),
    "Martin":   (15, 30),
    "Claypaky": (15, 30),
    "Chauvet":  (5, 15),
    "Elation":  (5, 15),
    "Astera":   (5, 10),
}
DEFAULT_PART_COUNT = (10, 25)

SHARED_PART_PROBABILITY = 0.15

# Canonical screw/washer parts — shared across most fixtures of a brand.
# (part_name, manufacturer_part_number, description)
SHARED_SCREWS = [
    ("M3 × 12mm screw",     "M3x12-PH", "Pan-head machine screw, M3 thread, 12mm length"),
    ("M4 × 16mm screw",     "M4x16-PH", "Pan-head machine screw, M4 thread, 16mm length"),
    ("M5 × 20mm screw",     "M5x20-PH", "Pan-head machine screw, M5 thread, 20mm length"),
    ("M6 × 25mm screw",     "M6x25-PH", "Pan-head machine screw, M6 thread, 25mm length"),
    ("M3 washer",           "W3-STD",   "Standard flat washer, M3"),
    ("M4 washer",           "W4-STD",   "Standard flat washer, M4"),
    ("M5 washer",           "W5-STD",   "Standard flat washer, M5"),
    ("#8 × 1\" wood screw", "8x1-WOOD", "Coarse-thread wood screw"),
]

SCREW_HOME_SHARE_PROBABILITY = 0.85
SCREW_CROSS_BRAND_PROBABILITY = 0.25


class Command(BaseCommand):
    help = "Seed coherent fixture-part links and chronological stock transactions."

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
            self.stderr.write("Missing parts or fixtures.")
            return

        now = timezone.now()

        with transaction.atomic():
            screw_parts = self._ensure_shared_screws()
            self._link_screws_to_fixtures(screw_parts, fixtures)
            self._link_fixtures_to_parts(parts, fixtures, screw_parts)
            self._promote_shared_links(fixtures, screw_parts)
            self._set_fixture_stock(fixtures)
            self._build_part_timelines(parts, screw_parts, user, now)

        self.stdout.write(self.style.SUCCESS(
            f"Stock seeded: {PartsOnFixture.objects.count()} fixture-part links, "
            f"{Transaction.objects.count()} transactions."
        ))

    def _ensure_shared_screws(self):
        screws = []
        distributors = list(Distributor.objects.all())
        for part_name, mfg_number, description in SHARED_SCREWS:
            part, _ = Part.objects.get_or_create(
                part_name=part_name,
                defaults={
                    "manufacturer_part_name": part_name.replace(" ", "_"),
                    "manufacturer_part_number": mfg_number,
                    "internal_part_name": f"INT-{mfg_number}",
                    "description_of_item": description,
                    "description_of_usage": "Fastener.",
                    "location": "Bin FASTENERS",
                    "last_purchased_from": "",
                    "amount_in_stock": 0,
                    "suggested_stock_amount": 200,
                    "suggested_minimum_stock_amount": 50,
                    "suggested_maximum_stock_amount": 300,
                    "qr_code": f"QR-{mfg_number}",
                },
            )
            if distributors:
                part.distributors.set(
                    random.sample(distributors, k=random.randint(1, min(3, len(distributors))))
                )
            screws.append(part)
        return screws

    def _link_screws_to_fixtures(self, screw_parts, fixtures):
        """Attach each screw to most fixtures of a home brand; sometimes cross-brand."""
        brands = list(Brand.objects.all())
        for screw in screw_parts:
            home_brand = random.choice(brands)
            for fixture in home_brand.fixtures.all():
                if random.random() < SCREW_HOME_SHARE_PROBABILITY:
                    PartsOnFixture.objects.update_or_create(
                        fixture=fixture,
                        part=screw,
                        defaults={"quantity_per_fixture": random.randint(4, 20)},
                    )

            if random.random() < SCREW_CROSS_BRAND_PROBABILITY:
                other_brands = [b for b in brands if b.pk != home_brand.pk]
                if other_brands:
                    other_brand = random.choice(other_brands)
                    other_fixtures = list(other_brand.fixtures.all())
                    if other_fixtures:
                        other_fixture = random.choice(other_fixtures)
                        PartsOnFixture.objects.update_or_create(
                            fixture=other_fixture,
                            part=screw,
                            defaults={"quantity_per_fixture": random.randint(4, 20)},
                        )

    def _link_fixtures_to_parts(self, parts, fixtures, screw_parts):
        """Per-fixture random fill, minus what screws already accounted for."""
        for fixture in fixtures:
            low, high = BRAND_PART_COUNTS.get(
                fixture.brand.name, DEFAULT_PART_COUNT
            )
            already = fixture.part_links.count()
            still_needed = max(0, random.randint(low, high) - already)
            if still_needed == 0:
                continue
            chosen = random.sample(parts, k=min(still_needed, len(parts)))
            for part in chosen:
                PartsOnFixture.objects.update_or_create(
                    fixture=fixture,
                    part=part,
                    defaults={"quantity_per_fixture": random.randint(1, 4)},
                )

    def _promote_shared_links(self, fixtures, screw_parts):
        """Randomly promote ~15% of non-screw links to a sibling fixture."""
        screw_pks = {s.pk for s in screw_parts}
        all_links = list(PartsOnFixture.objects.all())
        for link in all_links:
            if link.part_id in screw_pks:
                continue
            if random.random() < SHARED_PART_PROBABILITY:
                same_brand_fixtures = [
                    f for f in fixtures
                    if f.brand_id == link.fixture.brand_id
                    and f.pk != link.fixture_id
                ]
                candidates = same_brand_fixtures or [
                    f for f in fixtures if f.pk != link.fixture_id
                ]
                if candidates:
                    other_fixture = random.choice(candidates)
                    PartsOnFixture.objects.get_or_create(
                        fixture=other_fixture,
                        part=link.part,
                        defaults={"quantity_per_fixture": random.randint(1, 4)},
                    )

    def _set_fixture_stock(self, fixtures):
        for fixture in fixtures:
            fixture.stock_count = random.randint(2, 10)
            fixture.save(update_fields=["stock_count"])

    def _build_part_timelines(self, parts, screw_parts, user, now):
        """Chronological transactions per part. Screws get bulk stock."""
        screw_pks = {s.pk for s in screw_parts}
        all_parts = list(Part.objects.all())
        distributors = list(Distributor.objects.all())
        for part in all_parts:
            is_screw = part.pk in screw_pks
            fixture_links = list(part.fixture_links.all())
            required_per_set = sum(link.quantity_per_fixture for link in fixture_links)

            if is_screw:
                target_stock = random.randint(100, 400)
            else:
                target_stock = required_per_set * random.choice([1, 1, 2, 2, 3])

            event_count = random.randint(2, 6)
            event_dates = sorted(
                now - timedelta(
                    days=random.randint(0, 90),
                    minutes=random.randint(0, 1440),
                )
                for _ in range(event_count)
            )

            current_stock = 0
            for index, when in enumerate(event_dates):
                if index == 0 or random.random() < 0.55:
                    amount = max(1, random.randint(1, max(2, target_stock // 3 + 1)))
                    stock_before = current_stock
                    current_stock += amount
                    Transaction.objects.create(
                        part=part,
                        user=user,
                        amount_received=amount,
                        amount_taken=None,
                        deposit=True,
                        distributor=random.choice(list(part.distributors.all())),
                        stock_before=stock_before,
                        stock_after=current_stock,
                        occurred_on=when,
                    )
                else:
                    if current_stock <= 0:
                        continue
                    max_take = min(current_stock, max(1, target_stock // 2))
                    amount = random.randint(1, max_take)
                    stock_before = current_stock
                    current_stock -= amount
                    deposit_distributor = random.choice(distributors) if distributors else None
                    Transaction.objects.create(
                        part=part,
                        user=user,
                        amount_received=None,
                        amount_taken=amount,
                        deposit=False,
                        distributor=deposit_distributor,
                        stock_before=stock_before,
                        stock_after=current_stock,
                        occurred_on=when,
                    )

            part.amount_in_stock = current_stock
            part.save(update_fields=["amount_in_stock"])