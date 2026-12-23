from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from ..models import Brand, Fixture, Part


# ── Detail ──────────────────────────────────────────────────────
@login_required
def fixture_detail(request, pk):
    """Detail page for a single fixture."""
    fixture = get_object_or_404(
        Fixture.objects.select_related("brand"),
        pk=pk,
    )

    part_links = (
        fixture.part_links
        .select_related("part")
        .order_by("part__part_name")
    )

    return render(request, "inventory/fixture_detail.html", {
        "fixture": fixture,
        "part_links": part_links,
    })


# ── List ────────────────────────────────────────────────────────
@login_required
def fixture_list(request):
    """Paginated, filterable fixtures list with brand filter."""
    queryset = (
        Fixture.objects
        .select_related("brand")
        .order_by("brand__name", "model_name")
    )

    # Free-text search across brand name + model name
    q = (request.GET.get("query") or "").strip()
    if q:
        queryset = queryset.filter(
            Q(model_name__icontains=q)
            | Q(brand__name__icontains=q)
        )

    # Brand filter
    brand_id = (request.GET.get("brand") or "").strip()
    if brand_id:
        queryset = queryset.filter(brand_id=brand_id)

    # Pagination
    try:
        per_page = int(request.GET.get("per_page", 25))
    except ValueError:
        per_page = 25
    per_page = max(10, min(100, per_page))

    paginator = Paginator(queryset, per_page)
    page = paginator.get_page(request.GET.get("page", 1))

    # Brands for the filter dropdown
    brands = Brand.objects.order_by("name")

    context = {
        "page": page,
        "paginator": paginator,
        "pagination_target": "#fixture-rows",
        "query": q,
        "brand_id": brand_id,
        "per_page": per_page,
        "per_page_options": [10, 25, 50, 100],
        "brands": brands,
    }

    if request.headers.get("HX-Request") == "true":
        return render(request, "inventory/partials/fixture_rows.html", context)

    return render(request, "inventory/fixture_list.html", context)

