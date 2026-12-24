## 19.0.1.1.15 (2026-12-24)

- The agreement cost recompute gives the same result as the validation of the deliveries and
  of their returns. It no longer drops the deliveries sent to an address that is not the
  customer of the agreement or one of its contacts, and the validation adds only the service
  deliveries and their returns: a transfer of another operation type linked to the agreement
  no longer changes the cost (CONSUMABLE-008).
- A consumable added to an equipment type now also appears on the existing equipment of that
  type, and a consumable moved to another type follows it. Only that consumable is added or
  removed: the other consumables of the equipment stay as they are. The consumables added to
  a type before this version are not added automatically to the existing equipment
  (CONSUMABLE-009).

## 19.0.1.1.14 (2026-12-24)

- Returns made with the return wizard are now subtracted. The wizard gives a return the return
  operation type (for example *Receipts*), and only transfers of the service operation type
  were read. The remaining quantity, the agreement cost recompute and *Products delivered* now
  also follow the returns of the service deliveries, including returns of returns
  (CONSUMABLE-007).

## 19.0.1.1.13 (2026-12-24)

- The remaining consumable quantity is computed from the quantity actually delivered or
  returned, converted to the unit of measure of the product: a delivery of 1 dozen with a
  shelf life of 1,000 pages per unit now gives 12,000 pages, not 1,000 (CONSUMABLE-006).
  A partial delivery without backorder counts only what was delivered, and the cancelled
  moves of a done transfer no longer count.
- The maximum quantity check (`check_consumable`) converts the demand to the unit of
  measure of the product.

## 19.0.1.1.12 (2026-12-22)

- Consumable quantity and the transient `equipment_id` field now declare
  `@api.depends_context("equipment_id")`. Before, the value computed for the first
  equipment was reused from the cache for the next equipment of the same type read in the
  same transaction (CONSUMABLE-005).
- Consultant sheet added; the description no longer promises a "Recompute costs" button
  or an automatic maximum-quantity check, which the module does not have.

## 19.0.1.1.11 (2026-10-17)

- Own module description and summary (consumables per equipment, delivery costs per
  agreement, service efficiency report) instead of the text copied from the equipment
  module.

## 19.0.1.1.10 (2026-10-10)

- Service efficiency report: a global company rule limits the rows to the user's active
  companies. The report reuses the `stock.picking.report` SQL view under another model, so
  the company rule of that report did not apply and a user saw the figures of every
  company (CONSUMABLE-003).
- Service efficiency report: opening a record or reading all its fields no longer fails
  with "column create_uid does not exist"; the model is declared as a SQL view
  (`_auto = False`) and no longer gets log-access fields (CONSUMABLE-004).

## 19.0.1.1.9 (2026-10-02)

- Validating a delivery linked to a service agreement crashed with `AttributeError` on the
  removed `stock_valuation_layer_ids` field (Odoo 19 has no stock valuation layers). The
  agreement cost now uses the move valuation (`stock.move.value`) with the former sign
  (deliveries negative, returns positive), only for transfers completed by the call: a
  backorder wizard or a repeated validation no longer adds the cost twice. "Recompute
  costs" uses the same signed value (CONSUMABLE-002).

## 19.0.1.1.8 (2026-10-01)

- Efficiency report: meter usage is converted to the report unit with `_compute_quantity()`
  (Odoo 19 factor convention); 2 dozen now give 24 units instead of 0.1667.

## 19.0.1.1.7 (2026-09-30)

- Own module icon in the flat style of the other modules.
