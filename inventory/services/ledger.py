from datetime import datetime

from django.db.models import F

from inventory.models import Ledger, Part, Transaction, Order

def _low_stock_parts():
    return Part.objects.filter(
        suggested_minimum_stock_amount__isnull=False,
        amount_in_stock__lte=F("suggested_minimum_stock_amount"),
    ).order_by("part_name")


def build_ledger(period: str, start: datetime, end: datetime) -> str:
    supplier = f" ({transaction.supplier_name})" if transaction.supplier_name else ""
    lines = [
        f"{period.upper()} LEDGER — {start:%Y-%m-%d %H:%M} to {end:%Y-%m-%d %H:%M}",
        "",
    ]

    transactions = (
        Transaction.objects
        .filter(occurred_on__gte=start, occurred_on__lt=end)
        .select_related("part", "user")
        .order_by("occurred_on", "pk")
    )

    if not transactions:
        lines.append("No transactions in this period.")
    else:
        for transaction in transactions:
            direction = "+" if transaction.deposit else "-"
            amount = (
                transaction.amount_received if transaction.deposit
                else transaction.amount_taken
            )
            supplier = (
                f" ({transaction.supplier_name})"
                if transaction.supplier_name else ""
            )
            lines.append(
                f"{transaction.occurred_on:%Y-%m-%d %H:%M}  {direction}{amount or 0:>4}  "
                f"{transaction.part.part_name}{supplier}  by {transaction.user}"
            )

    open_orders = (
        Order.objects
        .filter(status="open", opened_at__lt=end)
        .select_related("user", "fixture__brand")
        .order_by("opened_at")
    )
    closed_orders = (
        Order.objects
        .filter(status="closed", closed_at__gte=start, closed_at__lt=end)
        .select_related("user", "fixture__brand")
        .order_by("closed_at")
    )

    if open_orders or closed_orders:
        lines += ["", "ORDERS:", ""]
        if open_orders:
            lines.append(" --:OPEN ORDERS:-- ")
            for order in open_orders:
                lines.append(
                    f"    #{order.pk} asset: {order.asset_tag} - "
                    f"{order.fixture.brand.name} {order.fixture.model_name} - "
                    f"{order.user}"
                )
                for line in order.parts_withdrawn_summary.splitlines():
                    lines.append(f"         {line}")
        if closed_orders:
            lines.append(" --:CLOSED ORDERS:-- ")
            for order in closed_orders:
                lines.append(
                    f"    #{order.pk} asset {order.asset_tag} - "
                    f"{order.fixture.brand.name} {order.fixture.model_name} - "
                    f"{order.user} (closed {order.closed_at:%Y-%m-%d %H:%M})"
                )
                for line in order.parts_withdrawn_summary.splitlines():
                    lines.append(f"         {line}")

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