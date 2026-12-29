from django.conf import settings
from django.db import models
from django.utils import timezone


class OrderEvent(models.Model):
    class Kind(models.TextChoices):
        OPENED = "opened", "Opened"
        WITHDRAWAL = "withdrawal", "Withdrawal"
        CLOSED = "closed", "Closed"
        CANCELLED = "cancelled", "Cancelled"
        REOPENED = "reopened", "Reopened"
        NOTE_EDITED = "note_edited", "Note edited"
        ASSET_TAG_EDITED = "asset_tag_edited", "Asset tag edited"

    order = models.ForeignKey(
        "inventory.Order",
        on_delete=models.CASCADE,
        related_name="events",
    )
    kind = models.CharField(max_length=32, choices=Kind.choices)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="order_events",
    )
    occurred_on = models.DateTimeField(default=timezone.now)

    # Only set for withdrawal events
    transaction = models.ForeignKey(
        "inventory.Transaction",
        null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="order_events",
    )

    # Only set for edit events (note_edited, asset_tag_edited)
    old_value = models.TextField(blank=True, default="")
    new_value = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["occurred_on", "pk"]

    def __str__(self):
        return f"#{self.order_id} {self.get_kind_display()} by {self.user}"