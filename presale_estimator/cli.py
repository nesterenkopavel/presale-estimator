"""Command-line interface for the estimation engine."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .catalog import load_catalog, load_rate_card
from .estimate import build_estimate
from .export import to_json, to_markdown
from .validation import has_blocking_issues, validate_estimate


def _load_inputs(args: argparse.Namespace):
    with Path(args.spec).open("r", encoding="utf-8") as handle:
        spec = json.load(handle)
    items = load_catalog(args.catalog)
    currency, rates = load_rate_card(args.rates)
    if args.currency:
        currency = args.currency.upper()
    return spec, items, rates, currency


def _print_summary(estimate, issues) -> None:
    print(f"Project:  {estimate.project}")
    print(f"Client:   {estimate.client or 'Example Client'}")
    print(f"Hours:    {estimate.total_hours:g}")
    print(f"Price:    {estimate.currency} {estimate.total_price:,.2f}")
    print(f"Cost:     {estimate.currency} {estimate.total_cost:,.2f}")
    print(f"Margin:   {estimate.margin_pct:.1f}%")
    if issues:
        print("\nValidation:")
        for issue in issues:
            print(f"  [{issue.level}] {issue.code}: {issue.message}")


def _build(args: argparse.Namespace) -> int:
    spec, items, rates, currency = _load_inputs(args)
    estimate = build_estimate(spec, items, rates, currency=currency)
    issues = validate_estimate(estimate, spec)
    _print_summary(estimate, issues)

    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    json_path = output.with_suffix(".json")
    markdown_path = output.with_suffix(".md")
    json_path.write_text(to_json(estimate), encoding="utf-8")
    markdown_path.write_text(to_markdown(estimate, issues), encoding="utf-8")
    print(f"\nJSON:     {json_path}")
    print(f"Proposal: {markdown_path}")

    if has_blocking_issues(issues):
        return 1
    if args.strict and issues:
        return 1
    return 0


def _validate(args: argparse.Namespace) -> int:
    spec, items, rates, currency = _load_inputs(args)
    estimate = build_estimate(spec, items, rates, currency=currency)
    issues = validate_estimate(estimate, spec)
    _print_summary(estimate, issues)
    if not issues:
        print("\nNo validation issues.")
    return 1 if has_blocking_issues(issues) or (args.strict and issues) else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="presale-estimator",
        description="Deterministic scope and rate-card estimation.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    build = subparsers.add_parser("build", help="Build JSON and Markdown outputs")
    build.add_argument("--spec", required=True)
    build.add_argument("--catalog", required=True)
    build.add_argument("--rates", required=True)
    build.add_argument("--out", default="out/estimate")
    build.add_argument("--currency")
    build.add_argument("--strict", action="store_true", help="Fail on warnings too")
    build.set_defaults(func=_build)

    validate = subparsers.add_parser("validate", help="Validate without writing files")
    validate.add_argument("--spec", required=True)
    validate.add_argument("--catalog", required=True)
    validate.add_argument("--rates", required=True)
    validate.add_argument("--currency")
    validate.add_argument("--strict", action="store_true")
    validate.set_defaults(func=_validate)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
