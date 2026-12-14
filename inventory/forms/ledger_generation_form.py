# inventory/forms.py
from django import forms
from ..models.ledger import Ledger

MAX_CUSTOM_RANGE_DAYS = 90


class LedgerGenerateForm(forms.Form):
    period = forms.ChoiceField(choices=Ledger.Period.choices)
    period_start = forms.DateTimeField()
    period_end = forms.DateTimeField()

    def clean(self):
        cleaned = super().clean()
        period = cleaned.get("period")
        start = cleaned.get("period_start")
        end = cleaned.get("period_end")

        if start and end and end <= start:
            raise forms.ValidationError("End must be after start.")

        if period == Ledger.Period.CUSTOM and start and end:
            span_days = (end - start).days
            if span_days > MAX_CUSTOM_RANGE_DAYS:
                raise forms.ValidationError(
                    f"Custom range is {span_days} days; maximum is "
                    f"{MAX_CUSTOM_RANGE_DAYS} days."
                )
        return cleaned