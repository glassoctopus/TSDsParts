from django.core.management.base import BaseCommand

from inventory.models import Brand, Fixture


BRANDS_AND_MODELS = {
    "Ayrton": ["Diablo", "Mistral", "Perseo", "Rivale", "Khamsin"],
    "Robe": ["MegaPointe", "Spikie", "Esprite", "T1 Profile", "BMFL", "Paintex"],
    "GLP": ["Impression X4", "JDC1", "X4 Atom", "Impression FR1"],
    "Astera": ["Titan Tube", "PixelBrick", "Helios Tube", "AX3 Lightdrop"],
    "Martin": ["MAC Aura", "MAC Viper", "Atomic Dot"],
    "Claypaky": ["Sharpy", "K20", "Xtylos"],
    "Chauvet": ["Maverick", "Rogue", "Colorband"],
    "Elation": ["Platinum", "Artiste", "KL Fresnel"],
}


class Command(BaseCommand):
    help = "Seed 8 brands and their fixtures (models)."

    def handle(self, *args, **opts):
        fixture_count = 0
        for brand_name, models in BRANDS_AND_MODELS.items():
            brand, _ = Brand.objects.update_or_create(name=brand_name)
            for model_name in models:
                Fixture.objects.update_or_create(
                    brand=brand,
                    model_name=model_name,
                    defaults={
                        "ip_rated": False,
                        "stock_count": 0,
                    },
                )
                fixture_count += 1
        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(BRANDS_AND_MODELS)} brands, "
                f"{fixture_count} fixtures."
            )
        )