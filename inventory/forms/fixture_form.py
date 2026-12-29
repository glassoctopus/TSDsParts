from django import forms
from django.forms import inlineformset_factory

from ..models import Fixture, PartsOnFixture


class FixturePartLinkForm(forms.ModelForm):
    """The per-row form for a PartsOnFixture link — the fixture side.

    Same shape as the part-form's PartFixtureLinkForm: the fixture's side of
    the M2M has the part select + the quantity, with the fixture FK implicit
    (the formset fills it from the parent).
    """

    class Meta:
        model = PartsOnFixture
        fields = ["part", "quantity_per_fixture"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["part"].required = False
        if not self.instance.pk:
            self.fields["quantity_per_fixture"].initial = None

    def clean(self):
        cleaned = super().clean()
        # An existing link whose part was cleared → mark for deletion
        if self.instance.pk and not cleaned.get("part"):
            cleaned["DELETE"] = True
        return cleaned


FixturePartLinkFormSet = inlineformset_factory(
    Fixture,
    PartsOnFixture,
    form=FixturePartLinkForm,
    fields=["part", "quantity_per_fixture"],
    extra=2,
    can_delete=True,
)


class FixtureForm(forms.ModelForm):
    class Meta:
        model = Fixture
        fields = [
            "brand",
            "model_name",
            "image",
            "ip_rated",
            "stock_count",
        ]