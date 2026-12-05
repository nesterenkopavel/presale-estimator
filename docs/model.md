# Estimation model

## Scope expansion

A scope spec references catalog items. Each item is expanded once per quantity:

```text
line_hours[role] = item_hours[role] × quantity
line_cost        = sum(line_hours[role] × rate.cost)
line_price       = sum(line_hours[role] × rate.price)
```

This keeps the catalog small and the spec readable. A second social kit is a
quantity, not a duplicate catalog entry.

## Phase roll-up

Phase totals sum the expanded lines. Phases are ordered as:

1. Research & Strategy
2. Visual Identity
3. Guidelines
4. Digital

Unknown phases are rejected at catalog load, so the export never has to guess.

## Commercial layer

Contingency is applied to both cost and price at the same percentage. Discount
is applied to the client price only. This means a discount directly reduces
margin and never reduces the internal cost base.

```text
total_price = (base_price × (1 + contingency)) × (1 - discount)
total_cost  = base_cost × (1 + contingency)
```

The engine rounds money to two decimals at each line and at each total. Small
rounding differences are expected when comparing against a spreadsheet that
rounds only at the end.

## Capacity check

```text
required_weekly_hours = total_hours / timeline_weeks
```

If this exceeds `capacity_hours_per_week`, the estimate gets a warning. The
capacity value is a planning assumption, not a measured team velocity. Set it
from the actual delivery model and review it after each project.

## Why validation is separate

`build_estimate` raises on malformed inputs: unknown items, bad percentages, or
missing rates. `validate_estimate` reports commercial judgement calls: low
margin, large discount, missing phase, capacity pressure. A malformed estimate
cannot be built; a risky estimate can be built and reviewed.

That separation keeps the calculation pure and makes the gates easy to tune
without touching the math.

## Extension points

* **Named resources:** add a resource layer that maps roles to people and
  availability. Keep the role-level estimate as the planning baseline.
* **Versioned rate cards:** store a rate card per year and require the spec to
  name one.
* **CRM export:** map `estimate.json` to your CRM payload in a separate adapter.
  Do not put CRM field names into the domain model.
* **Scenario comparison:** build the same spec with two rate cards and compare
  `economics.margin_pct` and `total_price`.
