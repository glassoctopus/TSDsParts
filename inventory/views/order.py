from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from ..forms import OrderForm, TransactionForm
from ..models import Brand, Fixture, Order, Part, Transaction


# ── Create ──────────────────────────────────────────────────────
@login_required
@require_http_methods(["GET", "POST"])
def order_create(request):
    if request.method == "POST":
        form = OrderForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            order.user = request.user
            order.save()
            part_pk = request.POST.get("from_part") or request.GET.get("from_part")
            if part_pk:
                return redirect(
                    f"{reverse('inventory:transaction_create', args=[part_pk])}?order={order.pk}"
                )
            # No part context — no order_detail view yet, so bounce to the dashboard.
            # Swap to redirect("inventory:order_detail", pk=order.pk) when that view exists.
            return redirect("inventory:order_detail", pk=order.pk)
    else:
        initial = {}
        part_pk = request.GET.get("from_part")
        if part_pk:
            part = Part.objects.filter(pk=part_pk).first()
            if part:
                fixtures = part.used_on_fixtures.all()
                if fixtures.count() == 1:
                    initial["fixture"] = fixtures.first()
        form = OrderForm(initial=initial)

    return render(request, "inventory/order_create.html", {
        "form": form,
        "from_part": request.GET.get("from_part") or "",
    })

@login_required
def order_detail(request, pk):
    """Detail page for a single order: identity, cascade picker, transactions, summary."""
    order = get_object_or_404(
        Order.objects.select_related("fixture", "fixture__brand", "user"),
        pk=pk,
    )

    transactions = (
        order.transactions
        .select_related("part", "user", "distributor")
        .order_by("-occurred_on")
    )

    withdrawal_summary = (
        order.transactions
        .filter(deposit=False, amount_taken__isnull=False)
        .values("part__id", "part__part_name", "part__amount_in_stock")
        .annotate(total_taken=Sum("amount_taken"))
        .order_by("part__part_name")
    )

    # Cascade context
    brands = Brand.objects.order_by("name")
    brand_id = (request.GET.get("brand") or "").strip()
    fixture_id = (request.GET.get("fixture") or "").strip()

    selected_brand = None
    fixtures_for_brand = Fixture.objects.none()
    total_models_for_brand = None
    total_parts_for_brand = None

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

    selected_fixture = None
    parts_for_fixture = Part.objects.none()
    total_parts_for_fixture = None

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

    total_brands = Brand.objects.count()
    total_models_in_inventory = Fixture.objects.count()
    total_parts_in_inventory = Part.objects.count()

    return render(request, "inventory/order_detail.html", {
        "order": order,
        "transactions": transactions,
        "withdrawal_summary": withdrawal_summary,
        "brands": brands,
        "selected_brand": selected_brand,
        "fixtures_for_brand": fixtures_for_brand,
        "selected_fixture": selected_fixture,
        "parts_for_fixture": parts_for_fixture,
        "brand_id": brand_id,
        "fixture_id": fixture_id,
        "part_id": "",
        "total_brands": total_brands,
        "total_models_for_brand": total_models_for_brand,
        "total_parts_for_brand": total_parts_for_brand,
        "total_parts_for_fixture": total_parts_for_fixture,
        "total_models_in_inventory": total_models_in_inventory,
        "total_parts_in_inventory": total_parts_in_inventory,
    })
    
@login_required
def part_pick_for_order(request, order_pk):
    """Part select's change fires this on order detail.

    HTMX: return the transaction form partial directly (for inline swap).
    Non-HTMX: redirect to the full-page transaction form.
    """
    part_pk = (request.GET.get("part") or "").strip()
    if not part_pk:
        return redirect("inventory:order_detail", pk=order_pk)

    part = get_object_or_404(Part, pk=part_pk)
    order = get_object_or_404(
        Order.objects.select_related("fixture", "fixture__brand"),
        pk=order_pk,
    )

    is_htmx = request.headers.get("HX-Request") == "true"

    if not is_htmx:
        return redirect(
            f"{reverse('inventory:transaction_create', args=[part_pk])}?order={order_pk}"
        )

    # HTMX — build the same context transaction_create builds for a GET,
    # and render the partial directly.
    part_fixtures = (
        part.used_on_fixtures
        .select_related("brand")
        .order_by("brand__name", "model_name")
    )
    same_brand_model_fixture = order.fixture if order.fixture else (part_fixtures.first() if part_fixtures else None)

    return render(request, "inventory/partials/transaction_form.html", {
        "form": TransactionForm(),
        "part": part,
        "order": order,
        "modal": False,
        "part_fixtures": part_fixtures,
        "same_brand_model_fixture": same_brand_model_fixture,
        "recent_user_transactions": Transaction.objects.none(),   # no success yet — empty
    })

# ── List ────────────────────────────────────────────────────────
@login_required
def order_list(request):
    """Paginated list of orders. 5 per page; pagination controls only if > 1 page."""
    queryset = (
        Order.objects
        .select_related("fixture", "fixture__brand", "user")
        .order_by("-opened_at")
    )

    # Free-text search across asset tag, fixture (brand + model), and username
    query = (request.GET.get("query") or "").strip()
    if query:
        queryset = queryset.filter(
            Q(asset_tag__icontains=query)
            | Q(fixture__model_name__icontains=query)
            | Q(fixture__brand__name__icontains=query)
            | Q(user__username__icontains=query)
        )

    # Status filter
    status_filter = (request.GET.get("status") or "").strip()
    if status_filter in (Order.Status.OPEN, Order.Status.CLOSED, Order.Status.CANCELLED):
        queryset = queryset.filter(status=status_filter)

    # User filter
    user_filter = (request.GET.get("user") or "").strip()
    if user_filter:
        queryset = queryset.filter(user__username=user_filter)

    # Pagination: fixed 5 per page
    per_page = 5
    paginator = Paginator(queryset, per_page)
    page = paginator.get_page(request.GET.get("page", 1))

    # Distinct usernames for the user filter dropdown
    usernames = (
        Order.objects
        .values_list("user__username", flat=True)
        .distinct()
        .order_by("user__username")
    )

    context = {
        "page": page,
        "paginator": paginator,
        "pagination_target": "#order-rows",
        "query": query,
        "status_filter": status_filter,
        "user_filter": user_filter,
        "per_page": per_page,
        "usernames": usernames,
        "status_choices": Order.Status.choices,
    }

    if request.headers.get("HX-Request") == "true":
        return render(request, "inventory/partials/order_rows.html", context)

    return render(request, "inventory/order_list.html", context)

# @login_required
# @require_POST
# def order_close(request, pk):
#     order = get_object_or_404(Order, pk=pk)
#     if order.status != Order.Status.OPEN:
#         return redirect("inventory:order_detail", pk=order.pk)
#     order.status = Order.Status.CLOSED
#     order.closed_at = timezone.now()
#     order.save(update_fields=["status", "closed_at"])
#     return redirect("inventory:order_detail", pk=order.pk)