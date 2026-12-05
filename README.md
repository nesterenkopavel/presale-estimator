# presale-estimator

A deterministic estimation engine for fast presale and tender responses in
branding and creative services. It turns a scope spec, a service catalog, and a
rate card into a reproducible estimate: role hours, phase totals, cost, price,
margin, validation gates, and a review-ready Markdown proposal.

This is the tool for the first commercial conversation, when a client sends a
fixed list of deliverables and needs a number before anyone has written a
detailed brief. It is deliberately **not** an AI tool: the numbers come from
explicit inputs, so two people can rebuild the same estimate and see exactly
where a difference comes from.

For an ambiguous brief that still needs to be decomposed into phases, roles, and
tracked hours, use
[scope-pilot](https://github.com/nesterenkopavel/scope-pilot).

## What it solves

Agency estimates often live in a spreadsheet where:

* hours per role are hidden inside a single line item;
* contingency and discount are applied in an arbitrary order;
* margin is checked after the proposal is already sent;
* the same scope is priced differently by two people.

`presale-estimator` makes the calculation auditable. Every deliverable expands
into role hours, every phase rolls up to cost and price, and the validation step
lists commercial and capacity risks before the document leaves the building.

## Pipeline

```text
 scope spec (JSON)          service catalog (JSON)        rate card (JSON)
        │                            │                          │
        └──────────────┬─────────────┴──────────────┬───────────┘
                       v                            v
              ┌──────────────────┐          ┌──────────────────┐
              │ build_estimate   │          │ validation gates │
              │ lines + phases   │─────────▶│ margin, capacity │
              └────────┬─────────┘          │ scope coverage   │
                       │                    └────────┬─────────┘
                       v                             v
              ┌──────────────────┐          ┌──────────────────┐
              │ estimate.json    │          │ proposal.md      │
              └──────────────────┘          └──────────────────┘
```

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

presale-estimator build \
  --spec examples/spec-rebrand.json \
  --catalog data/sample/catalog.json \
  --rates data/sample/rates.json \
  --out out/rebrand

presale-estimator validate \
  --spec examples/spec-campaign.json \
  --catalog data/sample/catalog.json \
  --rates data/sample/rates.json

pytest -q
```

The build command writes `out/rebrand.json` and `out/rebrand.md`:

```text
Project:  Brand system for Example Retail
Hours:    320
Price:    USD 39,787.00
Cost:     USD 16,790.40
Margin:   57.8%
```

All sample data is fictional. Replace it with your own catalog and rates.

## Inputs

### Rate card

```json
{
  "currency": "USD",
  "rates": {
    "strategist": { "cost": 55, "price": 130 },
    "art_director": { "cost": 60, "price": 145 },
    "designer": { "cost": 42, "price": 100 },
    "project_manager": { "cost": 38, "price": 85 }
  }
}
```

`cost` is the internal hourly cost. `price` is the client-facing hourly rate. A
price below cost is rejected at load time.

### Service catalog

Each item declares a phase, a description, and hours by role:

```json
{
  "id": "identity_system",
  "name": "Visual identity system",
  "phase": "visual_identity",
  "description": "Logo system, color, typography, layout, and applications.",
  "hours": {
    "strategist": 8,
    "art_director": 28,
    "designer": 60,
    "project_manager": 10
  }
}
```

Supported phases: `research_strategy`, `visual_identity`, `guidelines`, `digital`.
Supported roles: `strategist`, `art_director`, `designer`, `project_manager`.

### Scope spec

```json
{
  "project": "Brand system for Example Retail",
  "client": "Example Retail",
  "items": ["positioning", "identity_system", "brand_guidelines"],
  "contingency_pct": 10,
  "discount_pct": 0,
  "target_margin_pct": 45,
  "timeline_weeks": 12,
  "capacity_hours_per_week": 30,
  "notes": "Client supplies product photography."
}
```

An item can be a string or an object with a quantity:

```json
"items": [{ "id": "social_kit", "quantity": 2 }]
```

## Calculation order

The order is fixed and visible in the JSON output:

```text
line cost  = hours × role cost
line price = hours × role price
base cost  = sum(line cost)
base price = sum(line price)
contingency cost  = base cost × contingency_pct
contingency price = base price × contingency_pct
subtotal price    = base price + contingency price
discount          = subtotal price × discount_pct
total price       = subtotal price - discount
total cost        = base cost + contingency cost
margin            = (total price - total cost) / total price
```

Contingency is a financial reserve. It is not converted into planned hours,
because doing so hides the difference between "we planned this work" and "we
may need more room".

## Validation gates

`validate_estimate` returns explicit issues with a level and a code:

| Code | Level | Trigger |
| --- | --- | --- |
| `missing-client` | warning | Client name is blank. |
| `empty-scope` | error | No deliverables. |
| `negative-margin` | error | Cost exceeds price. |
| `margin-below-target` | warning | Margin below the spec target. |
| `large-discount` | warning | Discount above 15%. |
| `capacity-overload` | warning | Required weekly hours exceed capacity. |
| `missing-identity` | warning | No visual identity deliverable. |
| `no-project-management` | warning | No PM hours. |

The CLI exits non-zero on blocking errors. Add `--strict` to fail on warnings
as well, which is useful in CI for a proposal pipeline.

## Output

`estimate.json` contains the full calculation: every line, phase total, role
hours, economics, assumptions, and risks. It is the machine-readable source for
a CRM or document generator.

`proposal.md` is a human review document with scope, effort, phase summary,
economics, assumptions, and open questions. It is not a client contract; it is a
checked input for one.

## Project layout

```text
presale_estimator/
  models.py       catalog, rates, estimate structures
  catalog.py      JSON loading and validation
  estimate.py     deterministic calculation
  validation.py   commercial and capacity gates
  export.py       JSON and Markdown output
  cli.py          build and validate commands
data/sample/      fictional catalog and rate card
examples/         two scope specs and generated outputs
tests/
```

## Design decisions

* **No hidden spreadsheets.** Catalog hours and rates are versioned JSON files.
  A price change produces a reviewable diff.
* **Cost and price are separate.** Margin is computed from the rate card, not
  inferred from a target.
* **Phases are fixed but extensible.** Four phases match a typical branding
  engagement. Add a phase in one place and it flows through totals and exports.
* **The output is reproducible.** No model call, no clock, no random ordering.
  The same inputs produce byte-identical JSON.

## Limitations

* The engine does not allocate named people or check individual availability.
* It estimates planned hours, not actual burn. Use a time tracker for actuals.
* Taxes, payment terms, and currency conversion are out of scope.
* The catalog is a planning model. It should be reviewed after each engagement.

See `docs/model.md` for the calculation details and extension notes.

## License

MIT. See `LICENSE`.
