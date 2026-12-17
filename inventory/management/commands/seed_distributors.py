from django.core.management.base import BaseCommand

from inventory.models import Distributor


DISTRIBUTORS = [
    ("Apex Stage Supply", "https://apexstage.example.com", "Fast shipping, no weekend support."),
    ("Beacon Lighting Parts", "https://beaconlighting.example.com", ""),
    ("Crescent Theatrical", "https://crescenttheatrical.example.com", "Carries rare Astera spares."),
    ("Dovetail Rigging", "https://dovetailrigging.example.com", ""),
    ("Eastgate Pro Audio", "https://eastgateproaudio.example.com", "Best prices on Robe."),
    ("Foundry Photonics", "https://foundryphotonics.example.com", ""),
    ("Granite Cabling Co", "https://granitecabling.example.com", "Custom harnesses."),
]


class Command(BaseCommand):
    help = "Seed 7 distributors."

    def handle(self, *args, **opts):
        for name, website, notes in DISTRIBUTORS:
            Distributor.objects.update_or_create(
                name=name,
                defaults={"website": website, "notes": notes},
            )
        self.stdout.write(
            self.style.SUCCESS(f"Seeded {len(DISTRIBUTORS)} distributors.")
        )