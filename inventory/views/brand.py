from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, render

from ..models import Brand


# ── List ────────────────────────────────────────────────────────
@login_required
def brand_list(request):
    """Paginated, filterable brands list."""
    queryset = (
        Brand.objects
        .annotate(
            fixture_count=Count("fixtures", distinct=True),
        )
        .prefetch_related("fixtures")
        .order_by("name")
    )

    q = (request.GET.get("query") or "").strip()
    if q:
        queryset = queryset.filter(name__icontains=q)

    try:
        per_page = int(request.GET.get("per_page", 25))
    except ValueError:
        per_page = 25
    per_page = max(10, min(100, per_page))

    paginator = Paginator(queryset, per_page)
    page = paginator.get_page(request.GET.get("page", 1))

    context = {
        "page": page,
        "paginator": paginator,
        "pagination_target": "#brand-rows",
        "query": q,
        "per_page": per_page,
        "per_page_options": [10, 25, 50, 100],
    }

    if request.headers.get("HX-Request") == "true":
        return render(request, "inventory/partials/brand_rows.html", context)

    return render(request, "inventory/brand_list.html", context)


# ── Detail ──────────────────────────────────────────────────────
@login_required
def brand_detail(request, pk):
    """Detail page for a brand: its fixtures, in-stock summary."""
    brand = get_object_or_404(Brand, pk=pk)

    fixtures = (
        brand.fixtures
        .order_by("model_name")
    )

    return render(request, "inventory/brand_detail.html", {
        "brand": brand,
        "fixtures": fixtures,
    })