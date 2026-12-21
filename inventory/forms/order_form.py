from django import forms

from ..models import Order

class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["asset_tag", "fixture", "notes"]
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 2}),
        }