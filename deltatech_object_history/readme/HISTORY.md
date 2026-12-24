## 20.0.0.0.7 (2026-12-24)

- A row added with *Actions → Add history* has the *Related partner* and the *Parent name* filled in,
  as one added from the *History* button; *Resource Model* and *Resource ID* are read-only in that
  window.

## 20.0.0.0.6 (2026-12-04)

- Migration to Odoo 20. The access to a history row follows its document through
  `ir.access`: a global restriction on the searchable field `parent_access_read`
  replaces the `_search` / `_check_access` overrides (no longer called on 20.0), and
  the multi-company record rule becomes a global `ir.access` row. Behaviour is unchanged.
- The *History* counters on partners, invoices and transfers use one grouped query.
- The related partner must belong to the company of the history row (or be shared).

## 19.0.0.0.5 (2026-11-28)

- Consultant sheet, USAGE.md, RO + EN screenshots and the Apps demo GIF (tests/test_screenshots.py); description corrected after the code; Romanian translation completed.

## 19.0.0.0.4 (2026-10-03)

- Every internal user could search and read all history rows, including those of
  other companies and of documents they are not allowed to see. History rows now
  follow a multi-company record rule, and a row attached to a document is visible
  only to users who can read that document (search, count and direct reads alike).
  History of a deleted document, or of a model that is no longer installed, is
  visible only to *Object history admin* users.
- A new history row takes the company of its document when the document has one,
  instead of the active company.

## 19.0.0.0.3 (2026-09-30)

- Own module icon in the flat style of the other modules.

## 19.0.0.0.2 (2026-09-23)

- Translatable strings in code use `self.env._()` instead of `_()`, the Odoo 19
  convention (pylint-odoo `prefer-env-translation`). The translated messages are
  unchanged.
