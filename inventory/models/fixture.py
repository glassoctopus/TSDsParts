from django.db import models

class Fixture(models.Model):
    brand = models.ForeignKey("inventory.Brand", on_delete=models.PROTECT, related_name="fixtures")
    model_name = models.CharField(max_length=169, default="", blank=True)
    image = models.ImageField(upload_to="fixtures/", blank=True, null=True)
    ip_rated = models.BooleanField(default=False)
    stock_count = models.IntegerField(blank=True, default=0)
    
    def __str__(self):
        return f"{self.brand.name} {self.model_name}"
    
    @property
    def total_part_types(self):
        return self.parts.count()
    
    @property
    def parts_summary(self) -> str:
        links = (
            self.part_links
            .select_related("part")
            .prefetch_related("part__fixture_links__fixture")
            .order_by("part__part_name")
        )
        lines = []
        for fixture_part in links:
            others = [
                str(other_fixture_part.fixture)
                for other_fixture_part in fixture_part.part.fixture_links.all()
                if other_fixture_part.fixture_id != self.pk
            ]
            shared = f" [{', '.join(others)}]" if others else ""
            lines.append(
                f"{fixture_part.part.part_name} ×{fixture_part.quantity_per_fixture} "
                f"({fixture_part.part.amount_in_stock} in stock){shared}"
            )
        return "\n".join(lines) if lines else "No parts assigned."
