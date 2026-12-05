"""Domain models for the estimation engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

ROLE_LABELS = {
    "strategist": "Brand Strategist",
    "art_director": "Art Director",
    "designer": "Senior Designer",
    "project_manager": "Project Manager",
}

PHASE_LABELS = {
    "research_strategy": "Research & Strategy",
    "visual_identity": "Visual Identity",
    "guidelines": "Guidelines",
    "digital": "Digital",
}

PHASE_ORDER = [
    "research_strategy",
    "visual_identity",
    "guidelines",
    "digital",
]


@dataclass(frozen=True)
class RoleRate:
    cost: float
    price: float


@dataclass(frozen=True)
class CatalogItem:
    identifier: str
    name: str
    phase: str
    description: str
    hours: dict[str, float]


@dataclass
class EstimateLine:
    item_id: str
    name: str
    phase: str
    quantity: int
    hours: dict[str, float]
    cost: float
    price: float


@dataclass
class PhaseTotal:
    phase: str
    hours: float
    cost: float
    price: float


@dataclass
class Estimate:
    project: str
    client: str
    currency: str
    lines: list[EstimateLine]
    phase_totals: list[PhaseTotal]
    hours_by_role: dict[str, float]
    base_cost: float
    base_price: float
    contingency_pct: float
    contingency_cost: float
    contingency_price: float
    discount_pct: float
    discount_amount: float
    total_cost: float
    total_price: float
    margin_pct: float
    total_hours: float
    timeline_weeks: int
    capacity_hours_per_week: float
    target_margin_pct: float
    notes: str = ""
    assumptions: list[str] = field(default_factory=list)
    risks: list[str] = field(default_factory=list)

    @property
    def margin_amount(self) -> float:
        return round(self.total_price - self.total_cost, 2)

    def to_dict(self) -> dict[str, object]:
        return {
            "project": self.project,
            "client": self.client,
            "currency": self.currency,
            "lines": [
                {
                    "item_id": line.item_id,
                    "name": line.name,
                    "phase": line.phase,
                    "phase_label": PHASE_LABELS.get(line.phase, line.phase),
                    "quantity": line.quantity,
                    "hours": line.hours,
                    "cost": line.cost,
                    "price": line.price,
                }
                for line in self.lines
            ],
            "phase_totals": [
                {
                    "phase": total.phase,
                    "phase_label": PHASE_LABELS.get(total.phase, total.phase),
                    "hours": total.hours,
                    "cost": total.cost,
                    "price": total.price,
                }
                for total in self.phase_totals
            ],
            "hours_by_role": self.hours_by_role,
            "economics": {
                "base_cost": self.base_cost,
                "base_price": self.base_price,
                "contingency_pct": self.contingency_pct,
                "contingency_cost": self.contingency_cost,
                "contingency_price": self.contingency_price,
                "discount_pct": self.discount_pct,
                "discount_amount": self.discount_amount,
                "total_cost": self.total_cost,
                "total_price": self.total_price,
                "margin_pct": self.margin_pct,
                "margin_amount": self.margin_amount,
            },
            "total_hours": self.total_hours,
            "timeline_weeks": self.timeline_weeks,
            "capacity_hours_per_week": self.capacity_hours_per_week,
            "target_margin_pct": self.target_margin_pct,
            "notes": self.notes,
            "assumptions": self.assumptions,
            "risks": self.risks,
        }


def phase_sort_key(phase: str) -> tuple[int, str]:
    try:
        return PHASE_ORDER.index(phase), phase
    except ValueError:
        return len(PHASE_ORDER), phase


def role_hours_total(hours: dict[str, float]) -> float:
    return round(sum(hours.values()), 2)


def ensure_known_roles(hours: dict[str, float]) -> None:
    unknown = sorted(set(hours) - set(ROLE_LABELS))
    if unknown:
        raise ValueError(f"Unknown role(s): {', '.join(unknown)}")
    if any(value < 0 for value in hours.values()):
        raise ValueError("Role hours cannot be negative")


def optional_number(value: object, name: str) -> Optional[float]:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    return float(value)
