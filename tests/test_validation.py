from __future__ import annotations

import json
from pathlib import Path

from presale_estimator.catalog import load_catalog, load_rate_card
from presale_estimator.estimate import build_estimate
from presale_estimator.validation import has_blocking_issues, validate_estimate

ROOT = Path(__file__).resolve().parents[1]


def make_estimate():
    spec = json.loads((ROOT / "examples/spec-rebrand.json").read_text(encoding="utf-8"))
    items = load_catalog(ROOT / "data/sample/catalog.json")
    currency, rates = load_rate_card(ROOT / "data/sample/rates.json")
    return spec, build_estimate(spec, items, rates, currency=currency)


def test_sample_passes_without_blocking_issues():
    spec, estimate = make_estimate()
    issues = validate_estimate(estimate, spec)
    assert not has_blocking_issues(issues)
    assert all(issue.level != "error" for issue in issues)


def test_target_margin_warning_is_reported():
    spec, estimate = make_estimate()
    estimate.target_margin_pct = 75
    codes = {issue.code for issue in validate_estimate(estimate, spec)}
    assert "margin-below-target" in codes


def test_negative_margin_is_blocking():
    spec, estimate = make_estimate()
    estimate.total_cost = estimate.total_price + 100
    issues = validate_estimate(estimate, spec)
    assert has_blocking_issues(issues)
    assert {issue.code for issue in issues} >= {"negative-margin", "margin-negative"}


def test_missing_project_management_is_flagged():
    spec, estimate = make_estimate()
    estimate.hours_by_role["project_manager"] = 0
    codes = {issue.code for issue in validate_estimate(estimate, spec)}
    assert "no-project-management" in codes


def test_large_discount_is_flagged():
    spec = json.loads((ROOT / "examples/spec-campaign.json").read_text(encoding="utf-8"))
    items = load_catalog(ROOT / "data/sample/catalog.json")
    currency, rates = load_rate_card(ROOT / "data/sample/rates.json")
    spec["discount_pct"] = 20
    estimate = build_estimate(spec, items, rates, currency=currency)
    codes = {issue.code for issue in validate_estimate(estimate, spec)}
    assert "large-discount" in codes
