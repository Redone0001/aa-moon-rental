"""Exercise large moon selections and capture the real AA UI with fictional surveys."""

import json
from datetime import timedelta

from screenshots import BASE, OUT, session  # isort: skip

from django.apps import apps
from django.conf import settings
from django.contrib.auth.models import Permission, User
from django.db import transaction
from django.utils import timezone
from playwright.sync_api import sync_playwright

from moon_rental.models import Auction, Moon, SurveyOre
from moon_rental.services.rentals import open_auction


@transaction.atomic
def seed_structures(admin, moons):
    """Keep fictional Structures links in the disposable demo for repeat captures."""
    from allianceauth.eveonline.models import EveCorporationInfo
    from eveuniverse.models import (
        EveCategory,
        EveConstellation,
        EveGroup,
        EveMoon,
        EvePlanet,
        EveRegion,
        EveSolarSystem,
        EveType,
    )
    from structures.models import Owner, Structure

    admin.user_permissions.add(
        *Permission.objects.filter(
            content_type__app_label="structures",
            codename__in=["basic_access", "view_all_structures"],
        )
    )
    if Structure.objects.filter(eve_moon_id__in=[m.pk for m in moons]).exists():
        return
    category = EveCategory.objects.create(id=65, name="Structure", published=True)
    group = EveGroup.objects.create(id=1406, name="Refinery", eve_category=category, published=True)
    types = [
        EveType.objects.create(id=pk, name=name, eve_group=group, published=True)
        for pk, name in [(81826, "Metenox Moon Drill"), (35835, "Athanor"), (35836, "Tatara")]
    ]
    corporation = EveCorporationInfo.objects.create(
        corporation_id=98000001, corporation_name="Orbital Industries", corporation_ticker="ORB"
    )
    owner = Owner.objects.create(corporation=corporation)
    planets = {}
    for i, moon in enumerate(moons):
        if moon.solar_system not in planets:
            region = EveRegion.objects.create(id=10000003 + i, name=moon.region)
            constellation = EveConstellation.objects.create(
                id=20000001 + i, name=moon.constellation, eve_region=region
            )
            system = EveSolarSystem.objects.create(
                id=30000001 + i,
                name=moon.solar_system,
                eve_constellation=constellation,
                security_status=-0.5,
            )
            planets[moon.solar_system] = EvePlanet.objects.create(
                id=40000001 + i,
                name=f"{system.name} IV",
                eve_solar_system=system,
                eve_type=types[0],
            )
        if i % 5:
            planet = planets[moon.solar_system]
            linked = EveMoon.objects.create(id=moon.pk, name=moon.name, eve_planet=planet)
            Structure.objects.create(
                id=1000000000001 + i,
                name=f"{moon.solar_system} · Horizon {i + 1}",
                eve_type=types[i % 3],
                eve_moon=linked,
                eve_solar_system=planet.eve_solar_system,
                owner=owner,
            )


def capture():
    if (
        settings.SETTINGS_MODULE != "tests.settings"
        or settings.DATABASES["default"]["ENGINE"] != "django.db.backends.sqlite3"
    ):
        raise RuntimeError("Use only the disposable local SQLite demo.")
    moons = []
    for i in range(72):
        region = "Vale of the Silent" if i % 2 else "Tribute"
        moons.append(
            Moon(
                id=49990000 + i,
                name=f"{'J-A5QD' if i % 2 else 'M-OEE8'} IV - {i + 1}",
                solar_system="J-A5QD" if i % 2 else "M-OEE8",
                region=region,
                constellation="A3-T8B" if i % 2 else "4-7M1U",
                rarity=64 if i % 3 else 32,
                composition=[
                    {"type_id": 45506, "name": "Loparite", "percent": 35},
                    {"type_id": 45511, "name": "Monazite", "percent": 25},
                    {"type_id": 45492, "name": "Bitumens", "percent": 40},
                ],
                synced_at=timezone.now(),
            )
        )
    Moon.objects.bulk_create(moons)
    SurveyOre.objects.bulk_create(
        [
            SurveyOre(moon=moon, type_id=ore["type_id"], name=ore["name"])
            for moon in moons
            for ore in moon.composition
        ]
    )
    admin = User.objects.get(username="Rental Administrator")
    structures = apps.is_installed("structures")
    if structures:
        seed_structures(admin, moons)
    auction = open_auction(
        actor=admin,
        title="Regional moon programme",
        moon_ids=[moon.pk for moon in moons[:30]],
        ends_at=timezone.now() + timedelta(days=3),
        starts_on=(timezone.now() + timedelta(days=5)).date(),
        duration_months=3,
        minimum_bid="100000000",
    )
    cookies = {theme: session(admin.username, theme) for theme in ("darkly", "flatly")}
    errors = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for theme in cookies:
                context = browser.new_context(
                    viewport={"width": 1600, "height": 1050}, ignore_https_errors=True
                )
                context.add_cookies([cookies[theme]])
                page = context.new_page()
                page.on("pageerror", lambda error: errors.append(str(error)))

                def navigate(route, page=page):
                    response = page.goto(BASE + route, wait_until="networkidle")
                    assert response.status == 200

                def click(name, page=page):
                    page.get_by_role("button", name=name, exact=True).click()
                    page.wait_for_load_state("networkidle")

                def choose(field, *values, page=page):
                    summary = page.locator(f"#id_filter-{field}-value")
                    summary.click()
                    for value in values:
                        page.locator(f'[name="filter-{field}"][value="{value}"]').check()
                    page.keyboard.press("Escape")
                    assert not page.locator(".mr-filter[open]").count()

                navigate("/moon-rental/auctions/new/")
                page.locator('[name="title"]').fill("Regional moon programme")
                page.locator('[name="starts_on"]').fill("03/01/2030")
                page.locator('[name="ends_at"]').fill("01/01/2030 18:00")
                page.locator('[name="duration_months"]').fill("6")
                page.locator('[name="minimum_bid"]').fill("1200000000.12")
                page.locator('[name="billing_mode"]').select_option("once")
                page.locator('input[type="checkbox"][name="moons"]').first.check()
                assert page.locator("[data-moon-selection-count]").inner_text() == "1"
                click("Next moons")
                assert page.locator("[data-moon-selection-count]").inner_text() == "1"
                page.locator('input[type="checkbox"][name="moons"]').first.check()
                assert page.locator("[data-moon-selection-count]").inner_text() == "2"
                choose("region", "Vale of the Silent")
                choose("constellation", "A3-T8B")
                choose("rarity", "32", "64")
                choose("ore", "45506", "45511")
                if structures:
                    choose("structure", "any")
                click("Apply filters")
                assert page.locator('[name="filter-ore"]:checked').count() == 2
                assert page.locator("[data-moon-selection-count]").inner_text() == "2"
                assert page.locator('[name="title"]').input_value() == "Regional moon programme"
                assert page.locator('[name="minimum_bid"]').input_value() == "1200000000.12"
                assert page.locator('[name="billing_mode"]').input_value() == "once"
                assert not page.locator(".invalid-feedback").count()
                page.screenshot(path=str(OUT / f"moon-filters-auction-{theme}.png"), full_page=True)
                click("Select this page")
                assert int(page.locator("[data-moon-selection-count]").inner_text()) > 2
                click("Clear filters")
                assert not page.locator(".mr-filter input:checked").count()

                navigate("/moon-rental/rentals/assign/")
                page.locator('[name="price"]').fill("1200000000.12")
                page.locator('input[type="radio"][name="moon"]').first.check()
                click("Next moons")
                hidden = page.locator('input[type="hidden"][name="moon"]').input_value()
                page.locator('input[type="radio"][name="moon"]').first.check()
                click("Apply filters")
                assert page.locator('input[type="hidden"][name="moon"]').input_value() != hidden
                choose("region", "Tribute", "Vale of the Silent")
                choose("rarity", "64")
                if structures:
                    choose("structure", "35835", "35836")
                click("Apply filters")
                assert page.locator('[name="price"]').input_value() == "1200000000.12"
                if structures:
                    assert page.locator('[name="filter-structure"]:checked').count() == 2
                    page.locator("#id_filter-structure-value").click()
                    page.mouse.move(0, 0)
                page.screenshot(
                    path=str(OUT / f"moon-filters-assignment-{theme}.png"), full_page=True
                )

                navigate(f"/moon-rental/auctions/{auction.pk}/")
                assert page.locator("article").count() == 24
                choose("region", "Vale of the Silent")
                choose("rarity", "64")
                click("Apply filters")
                assert page.locator("article").count() == 10
                if structures:
                    choose("structure", "none")
                    click("Apply filters")
                    assert page.locator("article").count() == 2
                    assert page.locator("article").get_by_text("No visible structure").count() == 2
                page.screenshot(path=str(OUT / f"moon-filters-bidding-{theme}.png"), full_page=True)
                context.close()

            mobile = browser.new_context(
                **{**p.devices["iPhone 13"], "device_scale_factor": 1}, ignore_https_errors=True
            )
            mobile.add_cookies([cookies["darkly"]])
            page = mobile.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            for route in ("/moon-rental/auctions/new/", "/moon-rental/rentals/assign/"):
                page.goto(BASE + route, wait_until="networkidle")
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            if structures:
                page.locator("#id_filter-structure-value").tap()
                page.locator('[name="filter-structure"][value="any"]').tap()
                page.locator('[name="filter-structure"][value="81826"]').tap()
                page.locator('[name="filter-structure"][value="35835"]').tap()
                assert page.locator('[name="filter-structure"]:checked').count() == 2
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.get_by_role("heading", name="Find moons").evaluate("el => el.scrollIntoView()")
            page.screenshot(path=str(OUT / "moon-filters-mobile.png"), full_page=True)
            browser.close()
    finally:
        Moon.objects.filter(reserved_lot__auction=auction).update(reserved_lot=None)
        Auction.objects.filter(pk=auction.pk).delete()
        Moon.objects.filter(pk__in=[moon.pk for moon in moons]).delete()
    assert not errors, errors
    print(json.dumps({"screenshots": 7, "browser_errors": errors, "workflow": "passed"}))


if __name__ == "__main__":
    capture()
