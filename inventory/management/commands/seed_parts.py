import random

from django.core.management.base import BaseCommand

from inventory.models import Distributor, Part


PARTS_TEMPLATES = [
    ("LED Module", "Replacement LED module.", 2, 10),
    ("Power Supply", "Switched-mode PSU.", 1, 4),
    ("Fan Assembly", "Cooling fan.", 1, 6),
    ("Lens", "Optical lens.", 5, 20),
    ("Motor", "Pan/tilt motor.", 1, 3),
    ("Control Board", "Main control PCB.", 1, 2),
    ("DMX Cable", "XLR cable.", 10, 50),
    ("Gasket", "Weather gasket.", 5, 25),
    ("Display Panel", "Front display.", 1, 2),
    ("Belt", "Timing belt.", 2, 8),
    ("Sensor", "Position/hall sensor.", 2, 10),
    ("Driver", "Constant-current driver.", 2, 10),
]


class Command(BaseCommand):
    help = "Seed ~250 parts and their M2M links to distributors."

    def add_arguments(self, parser):
        parser.add_argument("--parts", type=int, default=250)
        parser.add_argument("--seed", type=int, default=42)

    def handle(self, *args, **opts):
        random.seed(opts["seed"])
        distributors = list(Distributor.objects.all())
        if not distributors:
            self.stderr.write("No distributors. Run seed_distributors first.")
            return

        target = opts["parts"]
        created_count = 0
        attempt = 0

        while created_count < target and attempt < target * 3:
            attempt += 1
            template, description, min_low, min_high = random.choice(PARTS_TEMPLATES)
            part_name = (
                f"{template} #{random.randint(1000, 9999)}"
            )
            part, was_created = Part.objects.get_or_create(
                part_name=part_name,
                defaults={
                    "manufacturer_part_name": part_name.replace(" ", "_"),
                    "manufacturer_part_number": f"MFG-{random.randint(100000, 999999)}",
                    "internal_part_name": f"INT-{random.randint(1000, 9999)}",
                    "description_of_item": description,
                    "description_of_usage": "General replacement part.",
                    "location": f"Bin {random.choice('ABCDEF')}-{random.randint(1, 40)}",
                    "last_purchased_from": "",
                    "amount_in_stock": 0,
                    "suggested_stock_amount": random.randint(min_low, min_high),
                    "suggested_minimum_stock_amount": min_low,
                    "suggested_maximum_stock_amount": min_high,
                    "qr_code": f"QR-{random.randint(10000000, 99999999)}",
                },
            )
            if was_created:
                created_count += 1

            # Assign 1..3 distributors on every part we touch
            chosen = random.sample(distributors, k=random.randint(1, 3))
            part.distributors.set(chosen)

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded ~{target} parts (new: {created_count})."
            )
        )