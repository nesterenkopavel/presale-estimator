"""Load and validate a rate card and a service catalog."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import (
    CatalogItem,
    PHASE_LABELS,
    ROLE_LABELS,
    RoleRate,
    ensure_known_roles,
)


def _load_json(path: str | Path) -> Any:
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_rate_card(path: str | Path) -> tuple[str, dict[str, RoleRate]]:
    payload = _load_json(path)
    if not isinstance(payload, dict):
        raise ValueError("Rate card must be a JSON object")
    currency = str(payload.get("currency", "USD")).upper()
    raw_rates = payload.get("rates")
    if not isinstance(raw_rates, dict) or not raw_rates:
        raise ValueError("Rate card must contain a non-empty 'rates' object")

    rates: dict[str, RoleRate] = {}
    for role, raw in raw_rates.items():
        if role not in ROLE_LABELS:
            raise ValueError(f"Unknown role in rate card: {role}")
        if not isinstance(raw, dict):
            raise ValueError(f"Rate for {role} must be an object")
        cost = float(raw.get("cost", 0))
        price = float(raw.get("price", 0))
        if cost < 0 or price <= 0:
            raise ValueError(f"Rate for {role} must have a positive price")
        if price < cost:
            raise ValueError(f"Price below cost for role: {role}")
        rates[role] = RoleRate(cost=cost, price=price)

    missing = sorted(set(ROLE_LABELS) - set(rates))
    if missing:
        raise ValueError(f"Rate card is missing role(s): {', '.join(missing)}")
    return currency, rates


def load_catalog(path: str | Path) -> list[CatalogItem]:
    payload = _load_json(path)
    if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
        raise ValueError("Catalog must be an object with an 'items' array")

    items: list[CatalogItem] = []
    seen: set[str] = set()
    for raw in payload["items"]:
        if not isinstance(raw, dict):
            raise ValueError("Every catalog item must be an object")
        identifier = str(raw.get("id", "")).strip()
        name = str(raw.get("name", "")).strip()
        phase = str(raw.get("phase", "")).strip()
        description = str(raw.get("description", "")).strip()
        hours = raw.get("hours", {})
        if not identifier or not name:
            raise ValueError("Catalog items need an id and a name")
        if identifier in seen:
            raise ValueError(f"Duplicate catalog id: {identifier}")
        if phase not in PHASE_LABELS:
            raise ValueError(f"Unknown phase for {identifier}: {phase}")
        if not isinstance(hours, dict) or not hours:
            raise ValueError(f"Catalog item {identifier} needs role hours")
        normalized_hours = {str(role): float(value) for role, value in hours.items()}
        ensure_known_roles(normalized_hours)
        if not any(normalized_hours.values()):
            raise ValueError(f"Catalog item {identifier} has no hours")
        seen.add(identifier)
        items.append(
            CatalogItem(
                identifier=identifier,
                name=name,
                phase=phase,
                description=description,
                hours=normalized_hours,
            )
        )
    return items


def index_catalog(items: list[CatalogItem]) -> dict[str, CatalogItem]:
    return {item.identifier: item for item in items}
