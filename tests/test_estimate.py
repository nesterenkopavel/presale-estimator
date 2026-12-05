from __future__ import annotations

import json
from pathlib import Path

import pytest

from presale_estimator.catalog import load_catalog, load_rate_card
from presale_estimator.estimate import build_estimate

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "data/sample/catalog.json"
RATES = ROOT / "data/sample/rates.json"
SPEC = ROOT / "examples/spec-rebrand.json"


def load_spec(path=SPEC):
    return json.loads(path.read_text(encoding="utf-8"))


def build(spec=None):
    items = load_catalog(CATALOG)
    currency, rates = load_rate_card(RATES)
    return build_estimate(spec or load_spec(), items, rates, currency=currency)


def test_build_sample_estimate():
    estimate = build()
    assert estimate.project.startswith("Brand system")
    assert estimate.total_hours == 320
    assert estimate.total_price > estimate.total_cost
    assert estimate.margin_pct > 50
    assert [total.phase for total in estimate.phase_totals] == [
        "research_strategy",
        "visual_identity",
        "guidelines",
        "digital",
    ]
    assert estimate.hours_by_role["project_manager"] > 0


def test_unknown_item_is_rejected():
    spec = load_spec()
    spec["items"] = ["does-not-exist"]
    with pytest.raises(ValueError, match="Unknown catalog item"):
        build(spec)


def test_discount_reduces_total_price():
    spec = load_spec()
    full = build(spec)
    spec["discount_pct"] = 10
    discounted = build(spec)
    assert discounted.total_price < full.total_price
    assert discounted.total_cost == full.total_cost
    assert discounted.margin_pct < full.margin_pct


def test_quantity_multiplies_line():
    spec = load_spec()
    spec["items"] = [{"id": "social_kit", "quantity": 2}]
    estimate = build(spec)
    assert len(estimate.lines) == 1
    assert estimate.lines[0].quantity == 2
    assert estimate.total_hours == 70


def test_invalid_percentages_are_rejected():
    spec = load_spec()
    spec["contingency_pct"] = 60
    with pytest.raises(ValueError, match="contingency_pct"):
        build(spec)
