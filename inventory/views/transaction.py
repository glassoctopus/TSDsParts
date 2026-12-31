from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import HttpResponse, get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods
from django.utils import timezone

from ..forms import TransactionForm
from ..models import Distributor, Order, Part, Transaction
from .order import order_detail_sections, _open_orders


# ── Create ──────────────────────────────────────────────────────
@login_required
@require_http_methods(["GET", "POST"])
def transaction_create(request, part_pk):
    part = get_object_or_404(Part, pk=part_pk)
    is_htmx = request.headers.get("HX-Request") == "true"

    order_pk = (request.POST.get("order") or request.GET.get("order") or "").strip()
    order = None
    if order_pk:
        order = (
            Order.objects
            .filter(
                pk=order_pk,
                status=Order.Status.OPEN,
            )
            .select_related("fixture", "fixture__brand")
            .first()
        )

    part_fixtures = (
        part.used_on_fixtures
        .select_related("brand")
        .order_by("brand__name", "model_name")
    )

    same_brand_model_fixture = None
    if order and order.fixture:
        same_brand_model_fixture = order.fixture
    elif part_fixtures:
        same_brand_model_fixture = part_fixtures.first()

    recent_user_transactions = (
        Transaction.objects
        .filter(user=request.user, occurred_on__gte=timezone.now() - timedelta(hours=1))
        .select_related("part", "order", "order__fixture", "order__fixture__brand")
        .order_by("-occurred_on")[:20]
    )

    if request.method == "POST":
        form = TransactionForm(request.POST)
        if form.is_valid():
            transaction = form.save(commit=False)
            transaction.part = part
            transaction.user = request.user
            transaction.order = order
            transaction.stock_before = part.amount_in_stock

            # New distributor override — if the operator typed a new name,
            # create it (or reuse an existing one) and use that instead of the
            # select's choice.
            new_distributor_name = (request.POST.get("new_distributor_name") or "").strip()
            if new_distributor_name:
                distributor, _ = Distributor.objects.get_or_create(
                    name=new_distributor_name,
                )
                transaction.distributor = distributor

            if transaction.inventory_check and transaction.inventory_amount_overwrite is not None:
                transaction.stock_after = transaction.inventory_amount_overwrite
            else:
                transaction.stock_after = (
                    transaction.stock_before
                    + (transaction.amount_received or 0)
                    + (transaction.amount_taken or 0)
                )

            transaction.save()
            part.amount_in_stock = transaction.stock_after
            part.save(update_fields=["amount_in_stock"])
            
            if transaction.order:
                transaction.order.record_withdrawal(transaction, request.user)

            recent_user_transactions = (
                Transaction.objects
                .filter(user=request.user, occurred_on__gte=timezone.now() - timedelta(hours=1))
                .select_related("part", "order", "order__fixture", "order__fixture__brand")
                .order_by("-occurred_on")[:20]
            )

            success_amount = transaction.amount_received or abs(transaction.amount_taken or 0)

            if is_htmx:
                if transaction.order:
                    response = HttpResponse(status=204)
                    response["HX-Redirect"] = reverse(
                        "inventory:order_detail", args=[transaction.order.pk]
                    )
                    return response

                form = TransactionForm()
                response = render(request, "inventory/partials/transaction_form.html", {
                    "form": form,
                    "part": part,
                    "order": order,
                    "success": True,
                    "success_deposit": transaction.deposit,
                    "success_amount": success_amount,
                    "modal": False,
                    "part_fixtures": part_fixtures,
                    "same_brand_model_fixture": same_brand_model_fixture,
                    "recent_user_transactions": recent_user_transactions,
                    "open_orders": _open_orders(request.user),
                })

                # OOB is kept for now — superseded by HX-Redirect above when an
                # order is attached, but retained in case a non-redirect order
                # path is reintroduced.
                if transaction.order:
                    oob_context = order_detail_sections(transaction.order)
                    oob_context["oob"] = True
                    response.write(
                        render(request, "inventory/partials/order_withdrawal_summary.html", oob_context).content.decode()
                    )
                    response.write(
                        render(request, "inventory/partials/order_transactions.html", oob_context).content.decode()
                    )
                return response

            if order:
                return redirect("inventory:order_detail", pk=order.pk)
            return redirect("inventory:part_detail", pk=part.pk)
    else:
        form = TransactionForm()

    if is_htmx:
        template = "inventory/partials/transaction_form.html"
    else:
        template = "inventory/transaction_form_page.html"

    return render(request, template, {
        "form": form,
        "part": part,
        "order": order,
        "open_orders": _open_orders(request.user),
        "modal": False,
        "part_fixtures": part_fixtures,
        "same_brand_model_fixture": same_brand_model_fixture,
        "recent_user_transactions": recent_user_transactions,
    })

@login_required
def transaction_detail(request, pk):
    """Read-only detail page for a single transaction."""
    transaction = get_object_or_404(
        Transaction.objects.select_related(
            "part",
            "user",
            "distributor",
            "order",
            "order__fixture",
            "order__fixture__brand",
        ),
        pk=pk,
    )

    return render(request, "inventory/transaction_detail.html", {
        "transaction": transaction,
    })

@login_required
def transaction_confirm(request, part_pk):
    """HTMX GET — renders the confirmation summary for a pending transaction."""
    part = get_object_or_404(Part, pk=part_pk)

    deposit = request.GET.get("deposit") == "true"
    try:
        amount = int(request.GET.get("amount") or "0")
    except ValueError:
        amount = 0

    distributor_id = (request.GET.get("distributor") or "").strip()
    distributor = Distributor.objects.filter(pk=distributor_id).first() if distributor_id else None

    order_pk = (request.GET.get("order") or "").strip()
    order = None
    if order_pk:
        order = Order.objects.filter(pk=order_pk, status=Order.Status.OPEN).first()

    stock_after = part.amount_in_stock + amount if deposit else part.amount_in_stock - amount

    return render(request, "inventory/partials/transaction_confirm.html", {
        "part": part,
        "deposit": deposit,
        "amount": amount,
        "distributor": distributor,
        "order": order,
        "stock_after": stock_after,
        "transaction_create_url": reverse("inventory:transaction_create", args=[part.pk]),
    })

# ── List ────────────────────────────────────────────────────────
@login_required
def transaction_list(request):
    queryset = (
        Transaction.objects
        .select_related("part", "user", "distributor")
        .order_by("-occurred_on")
    )

    q = (request.GET.get("query") or "").strip()
    if q:
        part_match = (
            Q(part__part_name__icontains=q)
            | Q(part__manufacturer_part_number__icontains=q)
            | Q(part__internal_part_name__icontains=q)
        )
        id_part = q.lstrip('#').strip()
        if id_part.isdigit():
            queryset = queryset.filter(part_match | Q(pk=int(id_part)))
        else:
            queryset = queryset.filter(part_match)

    user_filter = (request.GET.get("user") or "").strip()
    if user_filter:
        queryset = queryset.filter(user__username=user_filter)

    kind = (request.GET.get("kind") or "").strip()
    if kind == "deposit":
        queryset = queryset.filter(deposit=True)
    elif kind == "withdraw":
        queryset = queryset.filter(deposit=False)
        
    order_id = (request.GET.get("order") or "").strip()
    if order_id:
        queryset = queryset.filter(order_id=order_id)

    try:
        per_page = int(request.GET.get("per_page", 25))
    except ValueError:
        per_page = 25
    per_page = max(10, min(100, per_page))

    paginator = Paginator(queryset, per_page)
    page = paginator.get_page(request.GET.get("page", 1))

    usernames = (
        Transaction.objects
        .values_list("user__username", flat=True)
        .distinct()
        .order_by("user__username")
    )

    context = {
        "page": page,
        "paginator": paginator,
        "pagination_target": "#transaction-rows",
        "query": q,
        "user_filter": user_filter,
        "kind": kind,
        "order_filter": order_id,
        "per_page": per_page,
        "usernames": usernames,
        "per_page_options": [10, 25, 50, 100],
    }

    if request.headers.get("HX-Request") == "true":
        return render(request, "inventory/partials/transaction_rows.html", context)

    return render(request, "inventory/transaction_list.html", context)