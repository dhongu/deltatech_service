## 19.0.2.0.12 (2026-12-23)

- Fixed SERVICECYCLE-001: a cycle without a unit of measure caused a `TypeError` when the next
  invoice date of an agreement was computed (#192). The unit is now required; a cycle already
  saved without it gives a message that names the cycle to complete.
- Added the consultant sheet and the usage page with screenshots; completed the Romanian
  translation of the date ranges.

## 19.0.2.0.11 (2026-12-05)

- Fixed SERVICEBASE-001: *Generate Date Range* created again the monthly ranges archived by the
  user; archived ranges are now kept archived.
- `get_cycle()` is a record method (it was declared as a model method while reading the record).
- Field label corrected: "Date Range" (#289).

## 19.0.2.0.10 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 19.0.2.0.9 (2026-10-15)

- Apps Store main image regenerated with the redrawn module icon.

## 19.0.2.0.8 (2026-10-15)

- Module icon redrawn in the Terrabit house style: clean vector, 100x100 viewBox, no embedded image.

## 19.0.2.0.7 (2026-10-09)

- Apps Store banner (banner.json).

