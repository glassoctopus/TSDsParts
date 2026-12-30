from datetime import timedelta
import logging

from django.db.models import F
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from inventory.models import LowStockAlert, Part, Transaction
from inventory.services.posta import send_email

logger = logging.getLogger(__name__)

COOLDOWN = timedelta(hours=12)
MIN_LOW_PARTS = 2  # only alert when more than one part is low


@receiver(post_save, sender=Transaction)
def check_low_stock(sender, instance, created, **kwargs):
    if not created:
        return

    part = instance.part
    min_qty = part.suggested_minimum_stock_amount
    if min_qty is None:
        return

    crossed = instance.stock_before > min_qty and instance.stock_after <= min_qty
    if not crossed:
        return

    if LowStockAlert.objects.filter(sent_at__gte=timezone.now() - COOLDOWN).exists():
        return

    low_parts = Part.objects.filter(
        suggested_minimum_stock_amount__isnull=False,
        amount_in_stock__lte=F("suggested_minimum_stock_amount"),
    ).order_by("part_name")

    count = low_parts.count()
    if count < MIN_LOW_PARTS:
        return

    body = "\n".join(
        f"{p.part_name}: {p.amount_in_stock} in stock "
        f"(min {p.suggested_minimum_stock_amount})"
        for p in low_parts
    )
    try:
        send_email(
            subject=f"TSDsParts low stock: {count} parts need reorder",
            body=body,
        )
    except Exception:
        logger.exception("Low-stock alert email failed for part %s", part.pk)
    LowStockAlert.objects.create(part_count=count, body=body)