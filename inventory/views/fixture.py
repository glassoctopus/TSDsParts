from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q, Count, Exists, OuterRef, IntegerField, Subquery
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, redirect, render

from ..forms import FixtureForm, FixturePartLinkFormSet
from ..models import Brand, Fixture, PartsOnFixture

def _is_manager(user):
    """True if the user is a shop manager, staff, or superuser."""
    if user.is_superuser or user.is_staff:
        return True
    profile = getattr(user, "profile", None)
    return bool(profile and profile.manager)


# ── Create ──────────────────────────────────────────────────────
@login_required
def fixture_create(request):
    """Create a new fixture — manager only."""
    if not _is_manager(request.user):
        raise PermissionDenied

    if request.method == "POST":
        form = FixtureForm(request.POST, request.FILES)
        formset = FixturePartLinkFormSet(request.POST)
        if not form.is_valid():
            print("FORM ERRORS:", form.errors)
        if not formset.is_valid():
            print("FORMSET ERRORS:", formset.errors, formset.non_form_errors)
        if form.is_valid() and formset.is_valid():
            fixture = form.save()
            formset.instance = fixture
            formset.save()
            return redirect("inventory:fixture_detail", pk=fixture.pk)
    else:
        form = FixtureForm()
        formset = FixturePartLinkFormSet()

    return render(request, "inventory/fixture_form.html", {
        "form": form,
        "formset": formset,
        "is_create": True,
        "active_nav": "fixtures",
    })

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
    other_link = PartsOnFixture.objects.filter(
        part=OuterRef("part_id"),
    ).exclude(fixture=OuterRef("fixture_id"))
    
    shared_subquery = (
        PartsOnFixture.objects
        .filter(fixture=OuterRef("pk"))
        .filter(Exists(other_link))
        .values("fixture")
        .annotate(count=Count("part", distinct=True))
        .values("count")
    )
    
    queryset = (
        Fixture.objects
        .select_related("brand")
        .annotate(
            part_type_count=Count("parts", distinct=True),
            shared_part_count=Coalesce(
                Subquery(shared_subquery, output_field=IntegerField()),
                0,
            ),
        )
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

# ── Update ──────────────────────────────────────────────────────
@login_required
def fixture_update(request, pk):
    """Update an existing fixture — manager only."""
    if not _is_manager(request.user):
        raise PermissionDenied

    fixture = get_object_or_404(Fixture, pk=pk)

    if request.method == "POST":
        form = FixtureForm(request.POST, request.FILES, instance=fixture)
        formset = FixturePartLinkFormSet(request.POST, instance=fixture)
        if form.is_valid() and formset.is_valid():
            fixture = form.save()
            formset.save()
            return redirect("inventory:fixture_detail", pk=fixture.pk)
    else:
        form = FixtureForm(instance=fixture)
        formset = FixturePartLinkFormSet(instance=fixture)

    return render(request, "inventory/fixture_form.html", {
        "form": form,
        "formset": formset,
        "fixture": fixture,
        "is_create": False,
        "active_nav": "fixtures",
    })