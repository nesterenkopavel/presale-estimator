from __future__ import annotations

import json

import pytest

from presale_estimator.catalog import load_catalog, load_rate_card


def test_sample_catalog_loads():
    items = load_catalog("data/sample/catalog.json")
    assert len(items) == 11
    assert all(item.hours for item in items)


def test_rate_card_has_all_roles():
    currency, rates = load_rate_card("data/sample/rates.json")
    assert currency == "USD"
    assert set(rates) == {"strategist", "art_director", "designer", "project_manager"}


def test_duplicate_catalog_id_is_rejected(tmp_path):
    payload = {
        "items": [
            {"id": "x", "name": "X", "phase": "digital", "hours": {"designer": 1}},
            {"id": "x", "name": "X again", "phase": "digital", "hours": {"designer": 1}},
        ]
    }
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate"):
        load_catalog(path)


def test_unknown_role_is_rejected(tmp_path):
    payload = {
        "items": [
            {"id": "x", "name": "X", "phase": "digital", "hours": {"wizard": 1}}
        ]
    }
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="Unknown role"):
        load_catalog(path)


def test_rate_below_cost_is_rejected(tmp_path):
    payload = {
        "currency": "USD",
        "rates": {
            "strategist": {"cost": 100, "price": 50},
            "art_director": {"cost": 50, "price": 100},
            "designer": {"cost": 40, "price": 90},
            "project_manager": {"cost": 30, "price": 70},
        },
    }
    path = tmp_path / "rates.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="Price below cost"):
        load_rate_card(path)
