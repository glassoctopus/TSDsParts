from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import F, Q
from django.shortcuts import get_object_or_404, render, redirect

from ..forms import PartForm, PartFixtureLinkFormSet
from ..models import Brand, Fixture, Order, Part

# ── autocomplete ────────────────────────────────────────────────
@login_required
def part_autocomplete(request):
    """HTMX: suggestion items for the dashboard search autocomplete."""
    query = (request.GET.get("query") or "").strip()
    order_pk = (request.GET.get("order") or "").strip()

    order = None
    if order_pk:
        order = (
            Order.objects
            .filter(pk=order_pk, status=Order.Status.OPEN)
            .first()
        )

    if len(query) < 2:
        # Too short — return empty (no suggestions until 2+ chars)
        parts = Part.objects.none()
    else:
        parts = (
            Part.objects
            .filter(
                Q(part_name__icontains=query)
                | Q(manufacturer_part_name__icontains=query)
                | Q(manufacturer_part_number__icontains=query)
                | Q(internal_part_name__icontains=query)
            )
            .order_by("part_name")
        )

    return render(
        request,
        "inventory/partials/part_autocomplete.html",
        {"parts": parts, "query": query, "order": order},
    )

def _is_manager(user):
    """True if the user is a shop manager, staff, or superuser."""
    if user.is_superuser or user.is_staff:
        return True
    profile = getattr(user, "profile", None)
    return bool(profile and profile.manager)


# ── Create ──────────────────────────────────────────────────────
@login_required
def part_create(request):
    """Create a new part — manager only."""
    if not _is_manager(request.user):
        raise PermissionDenied

    if request.method == "POST":
        form = PartForm(request.POST, request.FILES)
        formset = PartFixtureLinkFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            part = form.save()
            formset.instance = part        # bind the formset to the saved part
            formset.save()
            return redirect("inventory:part_detail", pk=part.pk)
    else:
        form = PartForm()
        formset = PartFixtureLinkFormSet()

    return render(request, "inventory/part_form.html", {
        "form": form,
        "formset": formset,
        "is_create": True,
        "active_nav": "parts",
    })


# ── Update ──────────────────────────────────────────────────────
@login_required
def part_update(request, pk):
    """Update an existing part — manager only."""
    if not _is_manager(request.user):
        raise PermissionDenied

    part = get_object_or_404(Part, pk=pk)

    if request.method == "POST":
        form = PartForm(request.POST, request.FILES, instance=part)
        formset = PartFixtureLinkFormSet(request.POST, instance=part) 
        if form.is_valid():
            part = form.save()
            formset.save()
            return redirect("inventory:part_detail", pk=part.pk)
    else:
        form = PartForm(instance=part)
        formset = PartFixtureLinkFormSet(instance=part)  

    return render(request, "inventory/part_form.html", {
        "form": form,
        "formset": formset,  
        "part": part,
        "is_create": False,
        "active_nav": "parts",
    })

# ── Detail ──────────────────────────────────────────────────────
@login_required
def part_detail(request, pk):
    """Detail page for a single part."""
    part = get_object_or_404(Part, pk=pk)
    
    part_orders = (
        Order.objects
        .filter(transactions__part=part)
        .distinct()
        .select_related("fixture", "fixture__brand")
        .order_by("-opened_at")
    )

    open_orders_matching = (
        Order.objects
        .filter(
            created_by=request.user,
            status=Order.Status.OPEN,
            fixture__parts=part,
        )
        .select_related("fixture", "fixture__brand")
        .order_by("-opened_at")
    )

    open_orders_other = (
        Order.objects
        .filter(created_by=request.user, status=Order.Status.OPEN)
        .exclude(fixture__parts=part)
        .select_related("fixture", "fixture__brand")
        .order_by("-opened_at")
    )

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
    supplier_history = part.supplier_history.select_related("distributor")

    return render(request, "inventory/part_detail.html", {
        "part": part,
        "part_orders": part_orders,
        "open_orders_matching": open_orders_matching,
        "open_orders_other": open_orders_other,
        "recent_transactions": recent_transactions,
        "fixture_links": fixture_links,
        "supplier_history": supplier_history,
    })

# ── List ────────────────────────────────────────────────────────
@login_required
def part_list(request):
    """Paginated, filterable parts list with Brand → Fixture cascade."""
    queryset = Part.objects.all().order_by("part_name")

    # Free-text search — read "query" from the URL (matches the form's name="query")
    q = (request.GET.get("query") or "").strip()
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
    part_id = (request.GET.get("part") or "").strip()

    if part_id:
        queryset = queryset.filter(pk=part_id)
    elif fixture_id:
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
    selected_brand = None
    if brand_id:
        selected_brand = Brand.objects.filter(pk=brand_id).first()
        if selected_brand:
            fixtures_for_brand = (
                Fixture.objects
                .filter(brand_id=selected_brand.pk)
                .order_by("model_name")
            )
            total_models_for_brand = fixtures_for_brand.count()
            total_parts_for_brand = (
                Part.objects
                .filter(used_on_fixtures__brand_id=selected_brand.pk)
                .distinct()
                .count()
            )
        else:
            fixtures_for_brand = Fixture.objects.none()
            total_models_for_brand = None
            total_parts_for_brand = None
    else:
        fixtures_for_brand = Fixture.objects.none()
        total_models_for_brand = None
        total_parts_for_brand = None

    # Parts for the third dropdown — only populated if a fixture is selected
    selected_fixture = None
    if fixture_id:
        selected_fixture = (
            Fixture.objects
            .select_related("brand")
            .filter(pk=fixture_id)
            .first()
        )
        if selected_fixture:
            parts_for_fixture = (
                Part.objects
                .filter(used_on_fixtures__id=selected_fixture.pk)
                .distinct()
                .order_by("part_name")
            )
            total_parts_for_fixture = parts_for_fixture.count()
        else:
            parts_for_fixture = Part.objects.none()
            total_parts_for_fixture = None
    else:
        parts_for_fixture = Part.objects.none()
        total_parts_for_fixture = None

    # DB-wide totals for the fallback labels
    total_brands = Brand.objects.count()
    total_models_in_inventory = Fixture.objects.count()
    total_parts_in_inventory = Part.objects.count()

    context = {
        "page": page,
        "paginator": paginator,
        "pagination_target": "#part-rows",
        "query": q,
        "brand_id": brand_id,
        "fixture_id": fixture_id,
        "part_id": part_id,
        "low_stock": low_stock,
        "per_page": per_page,
        "per_page_options": [10, 25, 50, 100],
        "brands": brands,
        # "brand_parts": brand_parts,
        "selected_brand": selected_brand,
        "fixtures_for_brand": fixtures_for_brand,
        "selected_fixture": selected_fixture,
        "parts_for_fixture": parts_for_fixture,
        "total_brands": total_brands,
        "total_models_for_brand": total_models_for_brand,
        "total_parts_for_brand": total_parts_for_brand,
        "total_parts_for_fixture": total_parts_for_fixture,
        "total_models_in_inventory": total_models_in_inventory,
        "total_parts_in_inventory": total_parts_in_inventory,
    }

    if request.headers.get("HX-Request") == "true":
        return render(request, "inventory/partials/part_rows.html", context)

    return render(request, "inventory/part_list.html", context)


# ── Cascade endpoint: fixtures for a brand ──────────────────────
@login_required
def fixture_options(request):
    """HTMX: <option> tags for the model dropdown, filtered by ?brand=<pk>."""
    brand_id = (request.GET.get("brand") or "").strip()

    total_models_in_inventory = Fixture.objects.count()
    total_parts_in_inventory = Part.objects.count()

    brand = None
    fixtures = Fixture.objects.none()
    total_models_for_brand = None
    total_parts_for_brand = None
    brand_parts = Part.objects.none()
    
    order_pk = (request.GET.get("order") or "").strip()
    order = None
    if order_pk:
        order = Order.objects.filter(pk=order_pk, status=Order.Status.OPEN).first()

    if brand_id:
        brand = Brand.objects.filter(pk=brand_id).first()
        if brand:
            fixtures = (
                Fixture.objects
                .filter(brand_id=brand.pk)
                .order_by("model_name")
            )
            total_models_for_brand = fixtures.count()
            brand_parts = (
                Part.objects
                .filter(used_on_fixtures__brand_id=brand.pk)
                .distinct()
                .order_by("part_name")
            )
            total_parts_for_brand = brand_parts.count()

    return render(
        request,
        "inventory/partials/fixture_options.html",
        {
            "fixtures": fixtures,
            "selected_fixture_id": request.GET.get("selected") or "",
            "brand": brand,
            "order": order,
            "total_models_for_brand": total_models_for_brand,
            "total_models_in_inventory": total_models_in_inventory,
            "total_parts_for_brand": total_parts_for_brand,
            "total_parts_in_inventory": total_parts_in_inventory,
            "brand_parts": brand_parts,
        },
    )

# ── Cascade endpoint: parts for a fixture ───────────────────────
@login_required
def part_options(request):
    """HTMX: <option> tags for the parts dropdown, filtered by ?fixture=<pk>."""
    fixture_id = (request.GET.get("fixture") or "").strip()
    brand_id = (request.GET.get("brand") or "").strip()

    total_parts_in_inventory = Part.objects.count()

    fixture = None
    brand = None
    parts = Part.objects.none()
    total_parts_for_fixture = None
    total_parts_for_brand = None
    
    order_pk = (request.GET.get("order") or "").strip()
    order = None
    if order_pk:
        order = Order.objects.filter(pk=order_pk, status=Order.Status.OPEN).first()

    if fixture_id:
        fixture = (
            Fixture.objects
            .select_related("brand")
            .filter(pk=fixture_id)
            .first()
        )
        if fixture:
            parts = (
                Part.objects
                .filter(used_on_fixtures__id=fixture.pk)
                .distinct()
                .order_by("part_name")
            )
            total_parts_for_fixture = parts.count()
            brand = fixture.brand

    if not fixture and brand_id:
        brand = Brand.objects.filter(pk=brand_id).first()
        if brand:
            total_parts_for_brand = (
                Part.objects
                .filter(used_on_fixtures__brand_id=brand.pk)
                .distinct()
                .count()
            )

    return render(
        request,
        "inventory/partials/part_options.html",
        {
            "brand": brand,
            "fixture": fixture,
            "parts": parts,
            "selected_part_id": request.GET.get("selected") or "",     
            "order": order,
            "total_parts_for_fixture": total_parts_for_fixture,
            "total_parts_for_brand": total_parts_for_brand,
            "total_parts_in_inventory": total_parts_in_inventory,
        },
    )