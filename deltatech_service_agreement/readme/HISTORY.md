## 19.0.2.0.26 (2026-12-25)

- **Fixed** (#335): the same service could be invoiced twice.
  - A canceled invoice that is reset to draft takes its consumptions back. The reset is refused if they are already
    on another invoice, if they were deleted after the cancel, or if two canceled invoices of the same consumptions
    are reset together.
  - Automatic billing skips an agreement while its due date already has a consumption without invoice or a draft
    invoice, also when the date of the consumption was moved before the due date. The skipped agreements are written
    in the server log.
  - An invoice posted from the invoice list, from the confirmation wizard or by the automatic posting now updates the
    last invoice, the next invoice date and the total of its agreements. Before, only the **Confirm** button of the
    invoice did, so the same due date was invoiced again. An invoice dated in the future moves the date when it is
    really posted.
  - The last invoice is the one with the latest date. Posting an older invoice no longer moves the next invoice date
    back.
- **Changed**: an agreement with automatic billing no longer gets a new draft invoice every month while the previous
  one is not posted. Post the draft invoice, or invoice or delete the waiting consumption, and the next run continues.
  Consumptions within the free quantity, credit notes and draft invoices older than the last posted invoice do not
  stop the billing.

## 19.0.2.0.25 (2026-12-24)

- **Fixed** (#241): the invoice generated from an agreement had the fiscal position of the customer, but its lines
  kept the tax and the income account of the product. Both now go through the fiscal position of the invoice, in
  the company that invoices. If the tax of the product is included in the price and the fiscal position replaces
  it, the price keeps its untaxed amount. A correction keeps the tax and, from now on, the income account of the
  original invoice line. If the agreed price is the same, it also keeps the invoiced price, so a changed VAT rate or
  currency rate does not change the corrected amount. On a foreign currency invoice, check the rate of the
  correction: it must be the rate of the original invoice.
- **Fixed** (#240): the unit price was rounded to the invoice currency before it was multiplied by the quantity
  (1,000 x 1.001 was invoiced as 1,000.00). The unit price now keeps its decimals, also after a currency
  conversion, and only the line amount is rounded. **Group by service** adds up only the consumptions with exactly
  the same unit price.
- **Changed**: the amounts of the next invoices can differ from the previous ones. Existing invoices are not
  changed.

## 19.0.2.0.24 (2026-12-23)

- **Fixed**: the note on the service invoice showed the agreement date in ISO format. It now uses the date
  format of the user's language.
- **Fixed**: the "Services Agreements" filter was listed twice in the invoice search.
- **Fixed**: the agreement status bar referred to a status that does not exist ("quote"). It now shows
  "Draft" and "In Progress" (and "Terminated" for a terminated agreement).

## 19.0.2.0.23 (2026-12-23)

- **Fixed** (AGREEMENT-014): after an invoice was cancelled, the contract still showed it as "Last invoice"
  and kept the "Next invoice date" computed from it. Both now come from the last invoice that is still
  posted, or from the agreement date if there is none.
- **Tests**: the grouping key tests no longer leave the database sequences behind the existing records,
  which made the next tests fail with a duplicate key.

## 19.0.2.0.22 (2026-12-22)

- **Fixed** (AGREEMENT-013): the contract "Total invoiced" added the invoice lines in the invoice currency
  and showed the sum as company currency. It now adds, line by line, the amount posted in the accounts
  (company currency, at the rate of the invoice), and the credit notes that reverse the invoices of the
  contract are subtracted as soon as they are posted.
- **Fixed** (AGREEMENT-012): the distribution wizard failed with an error when a new reference was added to
  a consumption that had no reference. The missing reference is now treated as empty.
- **Fixed** (AGREEMENT-014): the native invoice cancel button did not release the consumptions, because the
  hook was on `action_cancel`, which does not exist on `account.move` in Odoo 19. The hook is now on
  `button_cancel`: the consumptions return to draft, unlinked from the invoice, and the totals are recomputed.
- **Fixed** (AGREEMENT-008): the billing automation prepared the consumptions before it looked for the sale
  journal. Without a journal the consumptions stayed uninvoiced and the contract was no longer selected on
  the next run. The journal is now checked first: a contract without journal is skipped, with a warning,
  and no consumption is created for it.

## 19.0.2.0.21 (2026-11-24)

- The demo GIF is kept only in English (`static/description/en/demo.gif`), the language of the Apps Store page; the Romanian copy is removed.

## 19.0.2.0.20 (2026-11-20)

- **Added**: consultant sheet (`readme/FISA_CONSULTANT.md`) with screenshots, the usage guide
  (`readme/USAGE.md`), the demo GIF and the screenshot test; the description was aligned with the code.

## 19.0.2.0.19 (2026-11-20)

- **Fixed** (AGREEMENT-015): the invoice grouping keys were plain numbers (partner, agreement or agreement
  line ID), so IDs from different tables could collide and put the consumptions of different customers
  on the same invoice, or attach a free consumption to another group. The key now includes its type, is
  computed in one place for both billing steps, and adding a consumption of another customer to an
  existing group is refused with an error.

## 19.0.2.0.18 (2026-10-17)

- The 19.0 release notes describe the access correctly: read rights for all internal
  users, no portal access.

## 19.0.2.0.17 (2026-10-16)

- **Fixed** (AGREEMENT-002): grouping invoice lines by service merged consumptions with different units
  of measure (e.g. Unit and Dozen) into one line in the first unit. Lines are now merged only when the
  unit of measure, the income account and the taxes are the same.
- **Fixed** (AGREEMENT-003): the next invoice date was not recomputed when the billing cycle (or its
  value/unit), the invoice day, the agreement date or the date of the last invoice changed.
- **Fixed** (AGREEMENT-004): automatic billing selected only the agreements due exactly today, so an
  agreement whose due date was missed (scheduler down or failed) was never billed again. Overdue
  agreements are now billed too, once per service period.
- **Fixed** (AGREEMENT-007): distributing a value with "Add to existing" kept only the unit price of the
  consumption and dropped its quantity; the existing value (quantity x unit price) is now kept.
- **Fixed** (AGREEMENT-010, AGREEMENT-011): the price change wizard and the billing preparation default
  used the user's default company instead of the active company (and, for the product sale price, the
  product company), so prices were converted with the wrong currency.

## 19.0.2.0.16 (2026-10-09)

- **Fixed** (AGREEMENT-005): the billing cron created the preparation wizard without the period it had
  found and then read a `consumption_ids` key that the preparation never returned, so automatic billing
  failed before any invoice. The cron now passes the period, company and agreements explicitly, collects
  the consumptions generated for all agreements (manual preparation also kept only the last agreement's
  consumptions in its result) and bills them per company and sale journal. Without exactly one service
  period for the current month the cron logs a warning and does nothing.
- **Fixed** (AGREEMENT-009): negative consumptions (corrections of a previous period) were capped at the
  positive quantity of the same product on the new invoice, so a lone correction became 0 while the
  consumption was still marked as billed, and the stored billed quantity differed from the invoice line.
  Corrections are now billed in full and the billed quantity is the same on the line and on the
  consumption. **Behavior change**: when the net value is negative a credit note is created instead of an
  invoice; a partial correction stays a negative line on the invoice.
  Each correction now references the invoice it corrects: the line description says "Correction of
  invoice <number> from <date>", the document reference lists the corrected invoices, and a credit note
  correcting a single invoice is linked to it. The correction line uses the taxes of the original invoice
  line (VAT rate of the original operation); if that line cannot be identified, a warning is posted in the
  document chatter. A correction without a posted original invoice is refused in manual billing and its
  agreement is skipped (with a log entry) by automatic billing.

## 19.0.2.0.15 (2026-10-09)

- Apps Store banner (banner.json).

## 19.0.2.0.14 (2026-10-06)

- The agreement dropdown shows the partner and the agreement date in a second, dimmed column;
  the plain name (`number / date`) is unchanged. The date format is read from the cached
  language data instead of searching `res.lang` on every computation.

## 19.0.2.0.13 (2026-10-03)

- Service billing converted consumption prices into the currency of the user's
  default company, even when the invoice was issued for another company. A EUR 100
  consumption of a EUR company, billed by a user whose default company uses RON,
  became a 500 line on the EUR invoice. Prices are now converted into the invoice
  currency (journal currency, otherwise the billing company currency) at the rates
  of the billing company. The invoice currency is set explicitly, and income account
  and taxes are taken for the billing company. Consumptions of another company are
  rejected. **Amounts change** for users whose default company differs from the
  billing company and for journals in a foreign currency.
- Stored consumption revenues are now in the currency of the consumption company,
  not in the currency of the default company of the user who triggered the
  computation. The upgrade recomputes the revenues of invoiced consumptions, so
  revenue figures change for multi-company / multi-currency databases.
- Agreement lines had no record rule: any internal user could read, and any service
  user could modify, lines of agreements of other companies. Lines now follow the
  multi-company rule of their agreement. Creating a line on an agreement, or moving
  a line to another agreement, requires write access on that agreement.

## 19.0.2.0.12 (2026-09-30)

- Own module icon in the flat style of the other modules.

## 19.0.2.0.11 (2026-09-24)

- Posting, cancelling or deleting an invoice or a payment no longer fails with an
  access error on *Service consumption* for users who have accounting rights but
  no service rights. The linked consumptions and agreements are now updated with
  elevated rights, still limited to the moves being processed. This also fixes the
  register-payment wizard, which deletes the draft payment move.

## 19.0.2.0.10 (2026-09-23)

- Translatable strings in code use `self.env._()` instead of `_()`, the Odoo 19
  convention (pylint-odoo `prefer-env-translation`). The translated messages are
  unchanged.
