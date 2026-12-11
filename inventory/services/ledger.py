from datetime import datetime

from django.db.models import F
from django.utils import timezone

from inventory.models import Ledger, Part, Transaction


def _low_stock_parts():
    return Part.objects.filter(
        suggested_minimum_stock_amount__isnull=False,
        amount_in_stock__lte=F("suggested_minimum_stock_amount"),
    ).order_by("part_name")


def build_ledger(period: str, start: datetime, end: datetime) -> str:
    txns = (
        Transaction.objects
        .filter(occurred_on__gte=start, occurred_on__lt=end)
        .select_related("part", "user")
        .order_by("occurred_on", "pk")
    )

    lines = [
        f"{period.upper()} LEDGER — {start:%Y-%m-%d %H:%M} to {end:%Y-%m-%d %H:%M}",
        "",
    ]

    if not txns:
        lines.append("No transactions in this period.")
    else:
        for tx in txns:
            direction = "+" if tx.deposit else "-"
            amount = tx.amount_received if tx.deposit else tx.amount_taken
            supplier = f" ({tx.supplier_name})" if tx.supplier_name else ""
            lines.append(
                f"{tx.occurred_on:%Y-%m-%d %H:%M}  {direction}{amount or 0:>4}  "
                f"{tx.part.part_name}{supplier}  by {tx.user}"
            )

    low = _low_stock_parts()
    if low:
        lines += ["", "REORDER SUGGESTIONS:", ""]
        for part in low:
            target = part.suggested_stock_amount or part.suggested_minimum_stock_amount
            lines.append(
                f"  {part.part_name}: {part.amount_in_stock} in stock, "
                f"min {part.suggested_minimum_stock_amount}, order to {target}"
            )

    return "\n".join(lines)


def persist_ledger(
    period: str,
    start: datetime,
    end: datetime,
    created_by=None,
) -> Ledger:
    body = build_ledger(period, start, end)
    return Ledger.objects.create(
        period=period,
        period_start=start,
        period_end=end,
        body=body,
        created_by=created_by,
    )