## 18.0.2.0.11 (2027-01-02)

- Cancelling an invoice with the standard *Cancel* button now releases its service
  consumptions, so the period can be invoiced again. The last and the next invoice
  dates of the agreement are computed again. A cancelled invoice reset to draft takes
  its consumptions back; this is refused if they were invoiced again or deleted.
- The unit price is no longer rounded to the company currency. The rounding is done on
  the line total, so small prices in a foreign currency are invoiced correctly. The
  invoice line keeps as many decimals as the *Product Price* decimal accuracy allows.
- The taxes and the income account of the invoice lines follow the fiscal position of
  the customer.

## 18.0.2.0.10 (2026-09-24)

- Posting, cancelling or deleting an invoice or a payment no longer fails with an
  access error on *Service consumption* for users who have accounting rights but
  no service rights. The linked consumptions and agreements are now updated with
  elevated rights, still limited to the moves being processed. This also fixes the
  register-payment wizard, which deletes the draft payment move.
