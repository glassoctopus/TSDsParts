from django import forms

from ..models import Distributor, Transaction


class TransactionForm(forms.ModelForm):
    # A single "amount" input is easier to use than two boxes
    # (amount_received / amount_taken). The view routes it to whichever
    # field is appropriate based on `deposit`.
    amount = forms.IntegerField(min_value=1, required=False,
                                widget=forms.NumberInput(attrs={"min": 1}))
    new_distributor_name = forms.CharField(required=False)

    class Meta:
        model = Transaction
        fields = [
            "deposit",
            "amount_received",
            "amount_taken",
            "inventory_check",
            "inventory_amount_overwrite",
            "distributor",
        ]
        widgets = {
            "inventory_amount_overwrite": forms.NumberInput(attrs={"min": 0}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make the raw fields optional — the view fills one of them
        # based on `amount` + `deposit`.
        self.fields["amount_received"].required = False
        self.fields["amount_taken"].required = False
        self.fields["amount_received"].widget = forms.HiddenInput()
        self.fields["amount_taken"].widget = forms.HiddenInput()
        self.fields["distributor"].queryset = Distributor.objects.all()
        self.fields["distributor"].required = False
        # Optional inventory-check override
        self.fields["inventory_check"].required = False
        self.fields["inventory_amount_overwrite"].required = False
        # New distributor name (not a model field — the view handles it)
        self.fields["new_distributor_name"].required = False

    def clean(self):
        cleaned = super().clean()
        # An order transaction is always a withdrawal.
        if self.data.get("order"):
            cleaned["deposit"] = False
        deposit = cleaned.get("deposit")
        amount = cleaned.get("amount")
        distributor = cleaned.get("distributor")
        inventory_check = cleaned.get("inventory_check")
        overwrite = cleaned.get("inventory_amount_overwrite")

        if inventory_check and overwrite is not None:
            pass
        elif amount is None:
            self.add_error("amount", "Enter an amount, or tick Inventory check with an overwrite value.")

        # Deposits require a distributor — parts come in from a supplier.
        if deposit and not distributor:
            # Unless the operator is adding a new distributor by name
            new_name = cleaned.get("new_distributor_name")
            if not new_name:
                self.add_error("distributor", "A deposit requires a distributor.")

        # Withdraw never carries a distributor.
        if not deposit:
            cleaned["distributor"] = None

        if amount is not None:
            if deposit:
                cleaned["amount_received"] = amount
                cleaned["amount_taken"] = None
            else:
                cleaned["amount_taken"] = -abs(amount)
                cleaned["amount_received"] = None

        return cleaned