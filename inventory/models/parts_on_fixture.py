from django.db import models

class PartsOnFixture(models.Model):
    part = models.ForeignKey("inventory.Part", on_delete=models.CASCADE, related_name="fixture_links",)
    fixture = models.ForeignKey("inventory.Fixture", on_delete=models.CASCADE, related_name="part_links")
    quantity_per_fixture = models.PositiveIntegerField(default=1)
    
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["fixture", "part"],
                name="unique_fixture_part",
            ),
        ]
        ordering = ["fixture", "part"]
    
    def __str__(self):
        return f"{self.fixture} - {self.part.part_name} x{self.quantity_per_fixture}"
