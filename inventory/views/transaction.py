from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_http_methods

from ..forms import TransactionForm
from ..models import Part, Transaction


# ── Create ──────────────────────────────────────────────────────
@login_required
@require_http_methods(["GET", "POST"])
def transaction_create(request, part_pk):
    part = get_object_or_404(Part, pk=part_pk)

    if request.method == "POST":
        form = TransactionForm(request.POST)
        if form.is_valid():
            transaction = form.save(commit=False)
            transaction.part = part
            transaction.user = request.user
            transaction.stock_before = part.amount_in_stock

            if transaction.inventory_check and transaction.inventory_amount_overwrite is not None:
                transaction.stock_after = transaction.inventory_amount_overwrite
            elif transaction.deposit:
                transaction.stock_after = transaction.stock_before + (transaction.amount_received or 0)
            else:
                transaction.stock_after = transaction.stock_before - (transaction.amount_taken or 0)

            transaction.save()
            part.amount_in_stock = transaction.stock_after
            part.save(update_fields=["amount_in_stock"])

            form = TransactionForm()  # blank for next entry
            return render(request, "inventory/partials/transaction_form.html",
                          {"form": form, "part": part, "success": True, "modal": True})
    else:
        form = TransactionForm()

    return render(request, "inventory/partials/transaction_form.html",
                  {"form": form, "part": part, "modal": True})


# ── List ────────────────────────────────────────────────────────
@login_required
def transaction_list(request):
    qs = (
        Transaction.objects
        .select_related("part", "user", "distributor")
        .order_by("-occurred_on")
    )

    q = (request.GET.get("q") or "").strip()
    if q:
        qs = qs.filter(
            Q(part__part_name__icontains=q)
            | Q(part__manufacturer_part_number__icontains=q)
            | Q(part__internal_part_name__icontains=q)
        )

    user_filter = (request.GET.get("user") or "").strip()
    if user_filter:
        qs = qs.filter(user__username=user_filter)

    kind = (request.GET.get("kind") or "").strip()
    if kind == "deposit":
        qs = qs.filter(deposit=True)
    elif kind == "withdraw":
        qs = qs.filter(deposit=False)

    try:
        per_page = int(request.GET.get("per_page", 25))
    except ValueError:
        per_page = 25
    per_page = max(10, min(100, per_page))

    paginator = Paginator(qs, per_page)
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
        "q": q,
        "user_filter": user_filter,
        "kind": kind,
        "per_page": per_page,
        "usernames": usernames,
        "per_page_options": [10, 25, 50, 100],
    }

    if request.headers.get("HX-Request") == "true":
        return render(request, "inventory/partials/transaction_rows.html", context)

    return render(request, "inventory/transaction_list.html", context)