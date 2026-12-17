from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import F, Q
from django.shortcuts import get_object_or_404, render

from ..models import Brand, Fixture, Part


# ── Detail ──────────────────────────────────────────────────────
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
    )

    return render(request, "inventory/part_detail.html", {
        "part": part,
        "recent_transactions": recent_transactions,
        "fixture_links": fixture_links,
        "supplier_history": supplier_history,
    })


# ── List ────────────────────────────────────────────────────────
@login_required
def part_list(request):
    """Paginated, filterable parts list with Brand → Fixture cascade."""
    queryset = Part.objects.all().order_by("part_name")

    # Free-text search
    q = (request.GET.get("q") or "").strip()
    if q:
        queryset = queryset.filter(
            Q(part_name__icontains=q)
            | Q(manufacturer_part_name__icontains=q)
            | Q(manufacturer_part_number__icontains=q)
            | Q(internal_part_name__icontains=q)
            | Q(qr_code__icontains=q)
        )

    # Cascade filters
    brand_id = (request.GET.get("brand") or "").strip()
    fixture_id = (request.GET.get("fixture") or "").strip()

    if fixture_id:
        queryset = queryset.filter(used_on_fixtures__id=fixture_id)
    elif brand_id:
        queryset = queryset.filter(used_on_fixtures__brand_id=brand_id)
    queryset = queryset.distinct()   # M2M join can duplicate rows

    # Low stock filter
    low_stock = request.GET.get("low_stock") == "1"
    if low_stock:
        queryset = queryset.filter(
            amount_in_stock__lte=F("suggested_minimum_stock_amount"),
            suggested_minimum_stock_amount__gt=0,
        )

    # Pagination
    try:
        per_page = int(request.GET.get("per_page", 25))
    except ValueError:
        per_page = 25
    per_page = max(10, min(100, per_page))

    paginator = Paginator(queryset, per_page)
    page = paginator.get_page(request.GET.get("page", 1))

    # Brands for the first dropdown
    brands = Brand.objects.order_by("name")

    # Fixtures for the second dropdown — only populated if a brand is selected
    if brand_id:
        fixtures_for_brand = (
            Fixture.objects
            .filter(brand_id=brand_id)
            .order_by("model_name")
        )
    else:
        fixtures_for_brand = Fixture.objects.none()

    context = {
        "page": page,
        "paginator": paginator,
        "q": q,
        "brand_id": brand_id,
        "fixture_id": fixture_id,
        "low_stock": low_stock,
        "per_page": per_page,
        "per_page_options": [10, 25, 50, 100],
        "brands": brands,
        "fixtures_for_brand": fixtures_for_brand,
    }

    if request.headers.get("HX-Request") == "true":
        return render(request, "inventory/partials/part_rows.html", context)

    return render(request, "inventory/part_list.html", context)


# ── Cascade endpoint: fixtures for a brand ──────────────────────
@login_required
def fixture_options(request):
    """HTMX: <option> tags for the model dropdown, filtered by ?brand=<pk>."""
    brand_id = (request.GET.get("brand") or "").strip()
    if brand_id:
        fixtures = Fixture.objects.filter(brand_id=brand_id).order_by("model_name")
    else:
        fixtures = Fixture.objects.none()

    return render(
        request,
        "inventory/partials/fixture_options.html",
        {"fixtures": fixtures, "selected_fixture_id": request.GET.get("selected") or ""},
    )