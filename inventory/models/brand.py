from django.db import models

class Brand(models.Model):
    name = models.CharField(max_length=113, unique=True, blank=False)
    
    def __str__(self):
        return self.name
    
    @property
    def fixtures_in_stock(self) -> str:
        lines = []
        for fixture in self.fixtures.order_by("model_name"):
            lines.append(f"{fixture.model_name}: {fixture.stock_count} in stock")
        return "\n".join(lines) if lines else "No fixtures for this brand"
