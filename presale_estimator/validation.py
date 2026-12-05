"""Validation gates for an estimate before it becomes a proposal."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .models import Estimate


@dataclass(frozen=True)
class Issue:
    level: str
    code: str
    message: str

    @property
    def is_blocking(self) -> bool:
        return self.level == "error"


def validate_estimate(
    estimate: Estimate, spec: dict[str, Any] | None = None
) -> list[Issue]:
    issues: list[Issue] = []
    spec = spec or {}

    if not estimate.client:
        issues.append(
            Issue("warning", "missing-client", "Client name is empty; use a placeholder.")
        )
    if not estimate.lines:
        issues.append(Issue("error", "empty-scope", "The estimate has no deliverables."))
    if estimate.total_price <= 0:
        issues.append(Issue("error", "zero-price", "The total price must be positive."))
    if estimate.total_cost > estimate.total_price:
        issues.append(
            Issue("error", "negative-margin", "The total cost exceeds the total price.")
        )
    effective_margin = (
        (estimate.total_price - estimate.total_cost) / estimate.total_price * 100
        if estimate.total_price
        else 0.0
    )
    if effective_margin < 0:
        issues.append(
            Issue("error", "margin-negative", "Margin is negative; reprice the scope.")
        )
    elif effective_margin < estimate.target_margin_pct:
        issues.append(
            Issue(
                "warning",
                "margin-below-target",
                f"Margin {effective_margin:.1f}% is below the "
                f"{estimate.target_margin_pct:.1f}% target.",
            )
        )
    if estimate.discount_pct > 15:
        issues.append(
            Issue(
                "warning",
                "large-discount",
                "Discount is above 15%; confirm the commercial rationale.",
            )
        )
    if estimate.timeline_weeks < 1:
        issues.append(Issue("error", "bad-timeline", "Timeline must be at least one week."))

    required_weekly = (
        estimate.total_hours / estimate.timeline_weeks
        if estimate.timeline_weeks
        else estimate.total_hours
    )
    if required_weekly > estimate.capacity_hours_per_week:
        issues.append(
            Issue(
                "warning",
                "capacity-overload",
                f"Effort needs {required_weekly:.1f} h/week against a "
                f"{estimate.capacity_hours_per_week:g} h/week assumption.",
            )
        )

    phases = {line.phase for line in estimate.lines}
    if "visual_identity" not in phases:
        issues.append(
            Issue(
                "warning",
                "missing-identity",
                "No visual identity deliverables are included; confirm the scope.",
            )
        )
    if "project_manager" not in {
        role for role, hours in estimate.hours_by_role.items() if hours > 0
    }:
        issues.append(
            Issue(
                "warning",
                "no-project-management",
                "No project management hours are included.",
            )
        )

    if spec.get("target_margin_pct") is not None and not 0 <= float(
        spec["target_margin_pct"]
    ) <= 80:
        issues.append(
            Issue("error", "bad-target-margin", "Target margin must be between 0 and 80.")
        )

    return issues


def has_blocking_issues(issues: list[Issue]) -> bool:
    return any(issue.is_blocking for issue in issues)
