from django import forms
from django.db.models import Exists, OuterRef, Q

from moon_rental.models import SurveyOre
from moon_rental.services.structures import filter_by_structure, visible_moon_structures


class FilterChoices(forms.CheckboxSelectMultiple):
    def __init__(self, placeholder):
        super().__init__(attrs={"class": "form-check-input"})
        self.placeholder = placeholder

    def value_from_datadict(self, data, files, name):
        # Also accept single values and blank "All" options from old auction links.
        values = super().value_from_datadict(data, files, name)
        if not isinstance(values, (list, tuple)):
            values = [values]
        return [value for value in values if value not in ("", None)]


class MoonFilters(forms.Form):
    q = forms.CharField(
        label="Moon or system",
        required=False,
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Search by name"}),
    )
    structure = forms.MultipleChoiceField(
        label="Structure", required=False, widget=FilterChoices("All moons")
    )
    region = forms.MultipleChoiceField(required=False, widget=FilterChoices("All regions"))
    constellation = forms.MultipleChoiceField(
        required=False, widget=FilterChoices("All constellations")
    )
    rarity = forms.MultipleChoiceField(required=False, widget=FilterChoices("All rarities"))
    ore = forms.MultipleChoiceField(
        label="Ore in survey", required=False, widget=FilterChoices("All surveyed ores")
    )

    def __init__(self, data=None, *, moons, user=None):
        super().__init__(data, prefix="filter")
        self.structures = visible_moon_structures(user)
        if self.structures is None:
            del self.fields["structure"]
        else:
            types = (
                self.structures.filter(eve_moon_id__in=moons.values("pk"))
                .order_by("eve_type__name", "eve_type_id")
                .values_list("eve_type_id", "eve_type__name")
                .distinct()
            )
            self.fields["structure"].choices = [
                ("any", "Any visible structure"),
                ("none", "No visible structure"),
                *types,
            ]
        for name in ("region", "constellation"):
            values = (
                moons.exclude(**{name: ""}).order_by(name).values_list(name, flat=True).distinct()
            )
            self.fields[name].choices = [(v, v) for v in values]
        rarities = moons.order_by("rarity").values_list("rarity", flat=True).distinct()
        self.fields["rarity"].choices = [(str(r), f"R{r}" if r else "Unknown") for r in rarities]
        ores = (
            SurveyOre.objects.filter(moon__in=moons)
            .order_by("name", "type_id")
            .values_list("type_id", "name")
            .distinct()
        )
        self.fields["ore"].choices = list(ores)

    def clean(self):
        data = super().clean()
        if self.structures is None and self.data.get(self.add_prefix("structure")):
            raise forms.ValidationError(
                "Structure filtering is unavailable. Clear the filters to continue."
            )
        return data

    def apply(self, moons):
        if not self.is_valid():
            return moons.none()
        for name in ("region", "constellation", "rarity"):
            if values := self.cleaned_data[name]:
                moons = moons.filter(**{f"{name}__in": values})
        if ores := self.cleaned_data["ore"]:
            moons = moons.filter(
                Exists(SurveyOre.objects.filter(moon_id=OuterRef("pk"), type_id__in=ores))
            )
        if structures := self.cleaned_data.get("structure"):
            moons = filter_by_structure(moons, self.structures, structures)
        if query := self.cleaned_data["q"]:
            moons = moons.filter(Q(name__icontains=query) | Q(solar_system__icontains=query))
        return moons
