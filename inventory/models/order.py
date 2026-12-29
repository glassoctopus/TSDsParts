# inventory/models/order.py
from django.conf import settings
from django.db import models
from django.db.models import Sum
from django.utils import timezone

from inventory.models.order_event import OrderEvent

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
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="orders_created",
    )
    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="orders_closed",
        null=True,
        blank=True,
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
                fields=["asset_tag"],
                condition=models.Q(status="open"),
                name="one_open_order_per_asset",
            ),
        ]

    def __str__(self):
        return (
            f"Order {self.pk} — asset {self.asset_tag} "
            f"({self.fixture.brand.name} {self.fixture.model_name}, {self.status})"
        )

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
     # ---------- event-writing methods ----------

    def _add_event(self, kind, user, **extra):
        return OrderEvent.objects.create(
            order=self, kind=kind, user=user, **extra,
        )

    @classmethod
    def open_for_asset(cls, asset_tag, fixture, user, notes=""):
        order = cls.objects.create(
            asset_tag=asset_tag, fixture=fixture, created_by=user, notes=notes,
        )
        order._add_event(OrderEvent.Kind.OPENED, user)
        return order

    def close(self, user):
        self.status = self.Status.CLOSED
        self.closed_at = timezone.now()
        self.closed_by = user
        self.save(update_fields=["status", "closed_at", "closed_by"])
        self._add_event(OrderEvent.Kind.CLOSED, user)

    def cancel(self, user):
        self.status = self.Status.CANCELLED
        self.closed_at = timezone.now()
        self.closed_by = user
        self.save(update_fields=["status", "closed_at", "closed_by"])
        self._add_event(OrderEvent.Kind.CANCELLED, user)

    def reopen(self, user):
        self.status = self.Status.OPEN
        self.closed_at = None
        self.closed_by = None
        self.save(update_fields=["status", "closed_at", "closed_by"])
        self._add_event(OrderEvent.Kind.REOPENED, user)

    def edit_notes(self, new_notes, user):
        old = self.notes
        if old == new_notes:
            return
        self.notes = new_notes
        self.save(update_fields=["notes"])
        self._add_event(
            OrderEvent.Kind.NOTE_EDITED, user,
            old_value=old, new_value=new_notes,
        )

    def edit_asset_tag(self, new_asset_tag, user):
        old = self.asset_tag
        if old == new_asset_tag:
            return
        self.asset_tag = new_asset_tag
        self.save(update_fields=["asset_tag"])
        self._add_event(
            OrderEvent.Kind.ASSET_TAG_EDITED, user,
            old_value=old, new_value=new_asset_tag,
        )

    def record_withdrawal(self, transaction, user):
        """Call after creating a Transaction with order=self."""
        self._add_event(
            OrderEvent.Kind.WITHDRAWAL, user, transaction=transaction,
        )

    # ---------- convenience queries ----------

    def events_by_user(self, user):
        return self.events.filter(user=user)