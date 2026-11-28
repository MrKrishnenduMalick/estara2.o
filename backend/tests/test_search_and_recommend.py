"""Search, budget rules, recommendations with reasons, comparison."""

from decimal import Decimal

from conftest import AGENT, login
from sqlalchemy import select

from app.models import Property
from app.properties import engine


async def test_filters(client, seeded) -> None:  # noqa: ANN001
    h = await login(client, AGENT)
    r = (await client.get("/api/properties?city=Kolkata&beds_min=3&beds_max=3", headers=h)).json()
    assert r["total"] > 0 and all(p["bedrooms"] == 3 and p["city"] == "Kolkata" for p in r["items"])
    r = (
        await client.get("/api/properties?price_max=5000000&currency=INR&listing=sale", headers=h)
    ).json()
    assert all(p["price"] <= 5_000_000 for p in r["items"])
    cheap = (await client.get("/api/properties?sort=price_asc&page_size=5", headers=h)).json()
    prices = [p["price_usd"] for p in cheap["items"]]
    assert prices == sorted(prices)
    usd = (await client.get("/api/properties?price_max=60000&currency=USD", headers=h)).json()
    assert all(p["price_usd"] <= 60000 for p in usd["items"])  # cross-currency cap
    f = (await client.get("/api/properties/facets", headers=h)).json()
    assert "India" in f["countries"] and f["total"] > 100


async def test_maximum_budget_is_never_exceeded(seeded) -> None:  # noqa: ANN001
    db = seeded
    for btype in ("maximum", "fixed", "preferred"):
        out = await engine.recommend(
            db,
            engine.Buyer(
                cities=["Kolkata"], budget=Decimal("6000000"), currency="INR", budget_type=btype
            ),
        )
        assert out["results"]
        for r in out["results"]:
            p = await db.scalar(select(Property).where(Property.property_code == r["property_id"]))
            assert p.price_amount <= Decimal("6000000"), (btype, p.price_amount)


async def test_flexible_budget_may_stretch_and_says_so(seeded) -> None:  # noqa: ANN001
    db = seeded
    b = engine.Buyer(
        cities=["Kolkata"],
        budget=Decimal("6000000"),
        currency="INR",
        budget_type="flexible",
        stretch_pct=15,
    )
    assert b.cap() == Decimal("6900000")
    out = await engine.recommend(db, b, limit=5)
    for r in out["results"]:
        p = await db.scalar(select(Property).where(Property.property_code == r["property_id"]))
        assert p.price_amount <= Decimal("6900000")
        if p.price_amount > Decimal("6000000"):
            assert r["label"] == "Slight stretch" or any(
                "above your budget" in w for w in r["why_it_fits"]
            )


async def test_recommendations_have_labels_reasons_and_exact_bedrooms(seeded) -> None:  # noqa: ANN001
    out = await engine.recommend(
        seeded,
        engine.Buyer(
            cities=["Kolkata"],
            bedrooms_min=3,
            bedrooms_max=3,
            budget=Decimal("20000000"),
            currency="INR",
            budget_type="maximum",
            purpose="family_home",
        ),
    )
    assert 1 <= len(out["results"]) <= 3
    labels = {r["label"] for r in out["results"]}
    assert len(labels) == len(out["results"])  # distinct labels
    for r in out["results"]:
        assert r["bedrooms"] == "3 bedrooms"
        assert r["why_it_fits"] and r["limitation"]
        assert "crore rupees" in r["price"] or "lakh rupees" in r["price"]


async def test_no_match_within_budget_says_so(seeded) -> None:  # noqa: ANN001
    out = await engine.recommend(
        seeded,
        engine.Buyer(
            cities=["Kolkata"], budget=Decimal("100000"), currency="INR", budget_type="maximum"
        ),
    )
    assert out["results"] == [] and "within the budget" in out["message"]


async def test_compare_names_winners(client, seeded) -> None:  # noqa: ANN001
    h = await login(client, AGENT)
    items = (
        await client.get("/api/properties?city=Kolkata&listing=sale&page_size=3", headers=h)
    ).json()["items"]
    r = await client.post(
        "/api/properties/compare", headers=h, json={"ids": [items[0]["id"], items[1]["id"]]}
    )
    out = r.json()
    assert r.status_code == 200 and len(out["properties"]) == 2
    assert "lower price" in out["winners"] and out["summary"].endswith(".")


async def test_public_site_needs_no_login(client, seeded) -> None:  # noqa: ANN001
    r = await client.get("/api/public/properties?city=Kolkata")
    assert r.status_code == 200 and r.json()["total"] > 0
    code = r.json()["items"][0]["code"]
    d = (await client.get(f"/api/public/properties/{code}")).json()
    assert d["demo_status"].startswith("FICTIONAL") and d["amenities"]
    assert (await client.get("/api/public/stats")).json()["properties"] > 0
