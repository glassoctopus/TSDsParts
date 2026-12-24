from django import forms
from django.forms import inlineformset_factory
from ..models import Part, PartsOnFixture

class PartFixtureLinkForm(forms.ModelForm):
    class Meta:
        model = PartsOnFixture
        fields = ["fixture", "quantity_per_fixture"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.fields["quantity_per_fixture"].initial = None

    def clean(self):
        cleaned = super().clean()
        # An existing link whose fixture was cleared → mark for deletion
        if self.instance.pk and not cleaned.get("fixture"):
            cleaned["DELETE"] = True
        return cleaned


PartFixtureLinkFormSet = inlineformset_factory(
    Part,
    PartsOnFixture,
    form=PartFixtureLinkForm,
    fields=["fixture", "quantity_per_fixture"],
    extra=2,
    can_delete=True,
)

class PartForm(forms.ModelForm):

    
    class Meta:
        model = Part
        fields = [
            "part_name",
            "manufacturer_part_name",
            "manufacturer_part_number",
            "internal_part_name",
            "image",
            "qr_code",
            "description_of_item",
            "description_of_usage",
            "distributors",
            "location",
            "last_purchased_from",
            "amount_in_stock",
            "suggested_stock_amount",
            "suggested_minimum_stock_amount",
            "suggested_maximum_stock_amount",
        ]
        widgets = {
            "description_of_item": forms.Textarea(attrs={"rows": 3}),
            "description_of_usage": forms.Textarea(attrs={"rows": 3}),
            "location": forms.Textarea(attrs={"rows": 2}),
            "distributors": forms.CheckboxSelectMultiple,
        }