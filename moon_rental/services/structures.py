"""Read current, permitted structure details without copying or changing upstream data."""

from collections import defaultdict

from django.apps import apps
from django.db.models import Exists, OuterRef, Q


def visible_moon_structures(user):
    """Use exactly the same scope for type choices, matching and display."""
    if (
        not user
        or not apps.is_installed("structures")
        or not user.has_perm("structures.basic_access")
    ):
        return None
    Structure = apps.get_model("structures", "Structure")
    return Structure.objects.visible_for_user(user).filter(eve_moon_id__isnull=False)


def filter_by_structure(moons, structures, choices):
    """Match any selected type or the absence of all visible structures."""
    linked = structures.filter(eve_moon_id=OuterRef("pk"))
    types = set(choices) - {"any", "none"}
    match = Q()
    if "none" in choices:
        match |= ~Q(Exists(linked))
    if "any" in choices:
        match |= Q(Exists(linked))
    elif types:
        match |= Q(Exists(linked.filter(eve_type_id__in=types)))
    return moons.filter(match)


def attach_moon_structures(moons, *, user):
    """Load displayed moons with one structure query and aa-structures visibility rules."""
    attach_visible_structures(moons, visible_moon_structures(user))


def attach_visible_structures(moons, visible):
    """Reuse the filter's visibility scope to avoid repeating corporation lookups."""
    moons = list(moons)
    by_moon = defaultdict(list)
    if visible is not None and moons:
        structures = (
            visible.filter(eve_moon_id__in={moon.pk for moon in moons})
            .order_by("eve_type__name", "name", "pk")
            .values("eve_moon_id", "eve_type__name", "name")
        )
        for structure in structures:
            by_moon[structure["eve_moon_id"]].append(
                {"type_name": structure["eve_type__name"], "name": structure["name"]}
            )
    for moon in moons:
        moon.structure_info_available = visible is not None
        moon.visible_structures = by_moon[moon.pk]
