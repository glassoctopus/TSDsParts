from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_http_methods

from ..forms import TransactionForm
from ..models import Part, Transaction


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
            # apply delta
            if transaction.deposit:
                transaction.stock_after = transaction.stock_before + (transaction.amount_received or 0)
            else:
                transaction.stock_after = transaction.stock_before - (transaction.amount_taken or 0)
            if transaction.inventory_check and transaction.inventory_amount_overwrite is not None:
                transaction.stock_after = transaction.inventory_amount_overwrite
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