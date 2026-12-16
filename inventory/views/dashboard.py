from django.contrib.auth.decorators import login_required
from django.db.models import F
from django.shortcuts import render

from ..models import Part, Transaction


@login_required
def dashboard(request):
    """Kiosk home: scan box + low-stock panel + recent transactions."""
    low_stock_qs = Part.objects.filter(
        amount_in_stock__lte=F("suggested_minimum_stock_amount"),
        suggested_minimum_stock_amount__gt=0,
    ).order_by("amount_in_stock", "part_name")

    low_stock_count = low_stock_qs.count()
    low_stock = low_stock_qs[:10]

    recent_transactions = (
        Transaction.objects.select_related("part", "user")
        .order_by("-occurred_on")[:10]
    )

    context = {
        "low_stock": low_stock,
        "low_stock_count": low_stock_count,
        "recent_transactions": recent_transactions,
    }
    return render(request, "inventory/dashboard.html", context)