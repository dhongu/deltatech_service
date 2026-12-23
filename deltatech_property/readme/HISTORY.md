## 19.0.1.0.9 (2026-12-23)

- Following a land or a building now gives access to it: its followers are copied to the
  maintenance equipment, which the access rules read. Existing followers are copied at upgrade.
- A room without a usage category no longer counts as *Bedroom*; it adds to no usage total
  until its usage type gets a *Category*. Existing rooms keep their value. The usage type list
  now shows the *Category*.
- The main menus moved from the `base` namespace to the module (migration script), so their
  translations are exported.
- New configuration menus *Land Category* and *Building Category*. The *Parent* field is shown
  only for building purposes.
- The total price is recomputed as soon as the price or the surface changes.

## 19.0.1.0.8 (2026-12-22)

- The usage type chosen on a room (*Room usage type*) now drives the area totals of the building.
  The usage type has a new *Category* field; the room *Room usage* is computed from it (and can
  still be set by hand when the type has no category). Before, the hidden *Room usage* stayed
  *Bedroom* for rooms classified through the type (PROPERTY-007). Existing rooms keep their
  value; set the *Category* on your usage types to recompute them.
- The *Room Usage* menu opens the usage types used by rooms (it opened another, unused model).
- *Common surface* is now computed (meeting room + lobby + staircase + kitchen + sanitary + access).
  *Useful surface* stays manual until its formula is confirmed.

## 19.0.1.0.7 (2026-12-04)

- Consultant sheet, USAGE.md, RO + EN screenshots and the Apps demo GIF (tests/test_screenshots.py).
- Romanian translation completed (diacritics, menus); the *Documents* button, *Row Code* and
  *Commissioning Date* labels are now in English in the code, translated in ro.po.
- DESCRIPTION.md aligned with the code (area totals, access rules).

## 19.0.1.0.6 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 19.0.1.0.5 (2026-10-16)

- When several buildings were recomputed together, the carpet, linoleum and wood cleaning
  areas, the window and door cleaning areas and the disinsection area of every building
  received the total of all their rooms. Each building now sums only its own rooms
  (PROPERTY-002).
- The check that the floor cleaning area of a room is not greater than its surface area
  was never applied. It now runs when a room is created or changed (PROPERTY-003).
- Searching a purpose by its numeric code ignored the restriction of the field (for
  example the parent purpose of the building) and returned a single result. The search
  now keeps that restriction and returns all the matching codes (PROPERTY-005).
- The room usage list field is now labelled "Room usage type", so it is no longer
  confused with "Room usage" in filters, grouping and exports (PROPERTY-006).

## 19.0.1.0.4 (2026-10-02)

- The access rights of the property models had no group, so public and portal users could
  read, create, change and delete rooms, building history, features and the property
  configuration. All the access rights now require an internal user (`base.group_user`).
  Rooms, building features and building history follow their building, like the
  maintenance equipment it is based on: only the companies of the user, and a simple
  internal user only sees the buildings he follows, while equipment managers see all of
  them. Land and building were already protected by the equipment rules (PROPERTY-004).

## 19.0.1.0.3 (2026-10-02)

- The building area fields referenced a compute method that did not exist, so they
  always stayed at zero. The area of each room usage (office, kitchen, garage, ...) is now
  the sum of the rooms of that usage; the total cleaned area is administrative +
  industrial + external and the total derating area is internal + external. The
  administrative and industrial cleaned areas and the internal derating area become
  editable inputs (PROPERTY-001).

## 19.0.1.0.2 (2026-09-30)

- Own module icon in the flat style of the other modules.
