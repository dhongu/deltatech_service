## 20.0.1.0.2 (2026-12-24)

- A service order gets the agreement of its equipment also when it is created from the *Orders* menu,
  directly or by choosing a notification.

## 20.0.1.0.1 (2026-12-05)

- Migration to 20.0. No functional change; companies in the screenshot test get a VAT
  (`is_company` is computed in 20).

## 19.0.1.0.1 (2026-12-04)

- Consultant sheet, RO + EN screenshots and the Apps demo GIF (tests/test_screenshots.py);
  USAGE.md updated with the real menus and screenshots.

## 19.0.1.0.0 (2026-10-17)

- Migration to 19.0. No functional change: the notification and the service order show
  the service agreement of the equipment, and the *New Delivery* button stays available
  only when the agreement type allows non-billable deliveries.
- Added tests for the agreement taken from the equipment and for the default values
  passed by the equipment and the notification.
