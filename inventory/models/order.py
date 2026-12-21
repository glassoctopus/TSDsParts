# inventory/models/order.py
from django.conf import settings
from django.db import models
from django.db.models import Sum
from django.utils import timezone

class Order(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"
        CANCELLED = "cancelled", "Cancelled"

    asset_tag = models.CharField(max_length=113)
    fixture = models.ForeignKey(
        "inventory.Fixture", 
        on_delete=models.PROTECT,
        related_name="orders",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="orders",
    )
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.OPEN,
    )
    opened_at = models.DateTimeField(default=timezone.now)
    closed_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-opened_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "asset_tag"],
                condition=models.Q(status="open"),
                name="one_open_order_per_user_asset",
            ),
        ]

    def __str__(self):
        return f"Order {self.pk} — asset {self.asset_tag} ({self.status})"
    
    @property
    def has_withdrawals(self):
        return self.transactions.filter(deposit=False).exists()

    @property
    def parts_withdrawn_summary(self) -> str:
        """Per-part withdrawal summary, one line per distinct part."""
        rows = (
            self.transactions
            .filter(deposit=False)
            .values("part__part_name", "part__amount_in_stock")
            .annotate(total_taken=Sum("amount_taken"))
            .order_by("part__part_name")
        )
        lines = [
            f"{row['part__part_name']} ×{row['total_taken']} "
            f"({row['part__amount_in_stock']} in stock)"
            for row in rows
            if row["total_taken"]
        ]
        return "\n".join(lines) if lines else "No parts withdrawn."