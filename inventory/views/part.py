from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render

from ..models import Part


@login_required
def part_detail(request, pk):
    """Detail page for a single part."""
    part = get_object_or_404(Part, pk=pk)

    recent_transactions = (
        part.transactions
        .select_related("user", "distributor")
        .order_by("-occurred_on")[:20]
    )

    fixture_links = (
        part.fixture_links
        .select_related("fixture", "fixture__brand")
        .order_by("fixture__brand__name", "fixture__model_name")
    )

    supplier_history = (
        part.supplier_history
        .select_related("distributor")
        .order_by("occurred_on")
    )

    return render(request, "inventory/part_detail.html", {
        "part": part,
        "recent_transactions": recent_transactions,
        "fixture_links": fixture_links,
        "supplier_history": supplier_history,
    })