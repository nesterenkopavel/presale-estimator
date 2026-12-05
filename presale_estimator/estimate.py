"""Build a deterministic estimate from a scope spec, a catalog, and a rate card."""

from __future__ import annotations

from typing import Any

from .catalog import index_catalog
from .models import (
    CatalogItem,
    Estimate,
    EstimateLine,
    PHASE_LABELS,
    PhaseTotal,
    RoleRate,
    ensure_known_roles,
    optional_number,
    phase_sort_key,
    role_hours_total,
)


def _money(value: float) -> float:
    return round(value, 2)


def _parse_items(raw_items: Any) -> list[tuple[str, int]]:
    if not isinstance(raw_items, list) or not raw_items:
        raise ValueError("Spec must contain a non-empty 'items' array")
    parsed: list[tuple[str, int]] = []
    for entry in raw_items:
        if isinstance(entry, str):
            parsed.append((entry, 1))
            continue
        if not isinstance(entry, dict):
            raise ValueError("Each spec item must be an id or an object")
        identifier = str(entry.get("id", "")).strip()
        quantity = int(entry.get("quantity", 1))
        if not identifier:
            raise ValueError("Spec item is missing an id")
        if quantity < 1:
            raise ValueError(f"Quantity must be positive for {identifier}")
        parsed.append((identifier, quantity))
    return parsed


def build_estimate(
    spec: dict[str, Any],
    catalog_items: list[CatalogItem],
    rates: dict[str, RoleRate],
    *,
    currency: str = "USD",
) -> Estimate:
    project = str(spec.get("project", "")).strip()
    client = str(spec.get("client", "")).strip()
    if not project:
        raise ValueError("Spec must include a project name")

    catalog = index_catalog(catalog_items)
    parsed_items = _parse_items(spec.get("items"))

    contingency_pct = float(spec.get("contingency_pct", 10))
    discount_pct = float(spec.get("discount_pct", 0))
    target_margin_pct = float(spec.get("target_margin_pct", 45))
    timeline_weeks = int(spec.get("timeline_weeks", 8))
    capacity = float(spec.get("capacity_hours_per_week", 30))

    if not 0 <= contingency_pct <= 50:
        raise ValueError("contingency_pct must be between 0 and 50")
    if not 0 <= discount_pct <= 50:
        raise ValueError("discount_pct must be between 0 and 50")
    if timeline_weeks < 1:
        raise ValueError("timeline_weeks must be at least 1")
    if capacity <= 0:
        raise ValueError("capacity_hours_per_week must be positive")

    lines: list[EstimateLine] = []
    hours_by_role: dict[str, float] = {role: 0.0 for role in rates}
    phase_hours: dict[str, dict[str, float]] = {}
    phase_cost: dict[str, float] = {}
    phase_price: dict[str, float] = {}
    base_cost = 0.0
    base_price = 0.0

    for identifier, quantity in parsed_items:
        item = catalog.get(identifier)
        if item is None:
            raise ValueError(f"Unknown catalog item: {identifier}")
        ensure_known_roles(item.hours)
        line_hours = {
            role: round(hours * quantity, 2) for role, hours in item.hours.items()
        }
        line_cost = _money(
            sum(line_hours.get(role, 0) * rates[role].cost for role in rates)
        )
        line_price = _money(
            sum(line_hours.get(role, 0) * rates[role].price for role in rates)
        )
        lines.append(
            EstimateLine(
                item_id=item.identifier,
                name=item.name,
                phase=item.phase,
                quantity=quantity,
                hours=line_hours,
                cost=line_cost,
                price=line_price,
            )
        )
        base_cost += line_cost
        base_price += line_price
        for role, hours in line_hours.items():
            hours_by_role[role] = round(hours_by_role.get(role, 0) + hours, 2)
        phase_hours.setdefault(item.phase, {})
        for role, hours in line_hours.items():
            phase_hours[item.phase][role] = round(
                phase_hours[item.phase].get(role, 0) + hours, 2
            )
        phase_cost[item.phase] = round(phase_cost.get(item.phase, 0) + line_cost, 2)
        phase_price[item.phase] = round(phase_price.get(item.phase, 0) + line_price, 2)

    phase_totals = [
        PhaseTotal(
            phase=phase,
            hours=role_hours_total(phase_hours[phase]),
            cost=phase_cost[phase],
            price=phase_price[phase],
        )
        for phase in sorted(phase_hours, key=phase_sort_key)
    ]

    contingency_cost = _money(base_cost * contingency_pct / 100)
    contingency_price = _money(base_price * contingency_pct / 100)
    subtotal_price = _money(base_price + contingency_price)
    discount_amount = _money(subtotal_price * discount_pct / 100)
    total_price = _money(subtotal_price - discount_amount)
    total_cost = _money(base_cost + contingency_cost)
    margin_pct = (
        round((total_price - total_cost) / total_price * 100, 2)
        if total_price
        else 0.0
    )
    total_hours = role_hours_total(hours_by_role)

    assumptions = [
        "Planned hours come from the catalog and the supplied rate card.",
        "Third-party licensing, media spend, and travel are excluded unless listed.",
        "One consolidated revision round per deliverable is included.",
        "Contingency is a financial reserve and is not converted into planned hours.",
        f"The timeline assumes {capacity:g} productive hours per week across the team.",
    ]
    risks: list[str] = []
    if margin_pct < target_margin_pct:
        risks.append(
            f"Margin {margin_pct:.1f}% is below the {target_margin_pct:.1f}% target."
        )
    required_weekly = total_hours / timeline_weeks if timeline_weeks else total_hours
    if required_weekly > capacity:
        risks.append(
            f"Planned effort needs {required_weekly:.1f} h/week, above the "
            f"{capacity:g} h/week capacity assumption."
        )
    if discount_pct > 10:
        risks.append(
            f"A {discount_pct:.1f}% discount is above the 10% review threshold."
        )
    if contingency_pct > 25:
        risks.append(
            f"Contingency {contingency_pct:.1f}% is high; confirm the scope basis."
        )
    if hours_by_role.get("project_manager", 0) <= 0:
        risks.append("No project management hours are included.")
    if total_hours > 80 and timeline_weeks < 3:
        risks.append("The effort is concentrated in a very short timeline.")

    return Estimate(
        project=project,
        client=client,
        currency=currency,
        lines=lines,
        phase_totals=phase_totals,
        hours_by_role={role: round(value, 2) for role, value in hours_by_role.items()},
        base_cost=_money(base_cost),
        base_price=_money(base_price),
        contingency_pct=contingency_pct,
        contingency_cost=contingency_cost,
        contingency_price=contingency_price,
        discount_pct=discount_pct,
        discount_amount=discount_amount,
        total_cost=total_cost,
        total_price=total_price,
        margin_pct=margin_pct,
        total_hours=total_hours,
        timeline_weeks=timeline_weeks,
        capacity_hours_per_week=capacity,
        target_margin_pct=target_margin_pct,
        notes=str(spec.get("notes", "")).strip(),
        assumptions=assumptions,
        risks=risks,
    )


def phase_label(phase: str) -> str:
    return PHASE_LABELS.get(phase, phase)
