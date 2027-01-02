# ©  2027 Deltatech
# See README.rst file on addons root folder for license details

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestAgreementBilling(AccountTestInvoicingCommon):
    @classmethod
    def get_default_groups(cls):
        return super().get_default_groups() | cls.env.ref("deltatech_service_base.group_service_manager")

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.today = fields.Date.today()
        cls.journal = cls.company_data["default_journal_sale"]
        cls.income = cls.company_data["default_account_revenue"]
        cls.tax_21 = cls.company_data["default_tax_sale"].copy({"name": "VAT 21%", "amount": 21.0})
        cls.customer = cls.env["res.partner"].create({"name": "Agreement customer"})
        cls.service = cls.env["product.product"].create(
            {"name": "Storage", "type": "service", "taxes_id": [(6, 0, cls.tax_21.ids)]}
        )
        cls.cycle = cls.env["service.cycle"].create({"name": "Monthly test", "value": 1, "unit": "month"})
        cls.period = cls.env["service.date.range"].create(
            {
                "name": "Billing test",
                "date_start": cls.today.replace(day=1),
                "date_end": fields.Date.end_of(cls.today, "month"),
            }
        )

    def _create_consumption(self, price=100.0, quantity=1, currency=None, **vals):
        currency = currency or self.env.company.currency_id
        agreement = self.env["service.agreement"].create(
            {
                "partner_id": self.customer.id,
                "cycle_id": self.cycle.id,
                "currency_id": currency.id,
                "agreement_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.service.id,
                            "quantity": quantity,
                            "price_unit": price,
                            "currency_id": currency.id,
                        },
                    )
                ],
                **vals,
            }
        )
        agreement.contract_open()
        consumption = agreement.agreement_line.do_billing_preparation(self.period)
        consumption.date_invoice = self.today
        return consumption

    def _bill(self, consumptions, **vals):
        wizard = (
            self.env["service.billing"]
            .with_context(active_ids=consumptions.ids)
            .create({"company_id": self.env.company.id, "journal_id": self.journal.id, **vals})
        )
        return self.env["account.move"].search(wizard.do_billing()["domain"])

    def _create_fiscal_position(self):
        income_mapped = self.income.copy({"name": "Mapped revenue"})
        tax_0 = self.tax_21.copy({"name": "VAT 0%", "amount": 0.0})
        position = self.env["account.fiscal.position"].create(
            {
                "name": "EU customer",
                "tax_ids": [(0, 0, {"tax_src_id": self.tax_21.id, "tax_dest_id": tax_0.id})],
                "account_ids": [(0, 0, {"account_src_id": self.income.id, "account_dest_id": income_mapped.id})],
            }
        )
        return position, tax_0, income_mapped

    def test_cancel_releases_consumption(self):
        consumption = self._create_consumption()
        agreement = consumption.agreement_id
        move = self._bill(consumption)
        move.action_post()
        self.assertEqual(consumption.state, "done")
        self.assertEqual(agreement.last_invoice_id, move)

        move.button_cancel()

        self.assertEqual(move.state, "cancel")
        self.assertEqual(consumption.state, "draft")
        self.assertFalse(consumption.invoice_id)
        self.assertFalse(agreement.last_invoice_id)
        self.assertEqual(agreement.total_invoiced, 0.0)

    def test_reopened_invoice_takes_back_consumption(self):
        consumption = self._create_consumption()
        move = self._bill(consumption)
        move.action_post()
        move.button_cancel()
        move.button_draft()
        self.assertEqual(consumption.state, "done")
        self.assertEqual(consumption.invoice_id, move)

    def test_reset_posted_invoice_keeps_consumption(self):
        consumption = self._create_consumption()
        move = self._bill(consumption)
        move.action_post()
        move.button_draft()
        self.assertEqual(consumption.state, "done")
        self.assertEqual(consumption.invoice_id, move)

    def test_invoice_billed_again_cannot_be_reopened(self):
        consumption = self._create_consumption()
        move = self._bill(consumption)
        move.button_cancel()
        new_move = self._bill(consumption)
        self.assertEqual(consumption.invoice_id, new_move)
        with self.assertRaises(UserError):
            move.button_draft()

    def test_invoice_with_deleted_consumption_cannot_be_reopened(self):
        consumption = self._create_consumption()
        move = self._bill(consumption)
        move.button_cancel()
        consumption.unlink()
        with self.assertRaises(UserError):
            move.button_draft()

    def test_unit_price_is_not_rounded(self):
        """0,117 EUR la cursul 5 = 0,585: 1000 de etichete costa 585, nu 590."""
        self.service.taxes_id = False
        foreign = self.setup_other_currency("CHF", rates=[("1900-01-01", 0.2)])
        self.env.ref("product.decimal_price").digits = 4
        consumption = self._create_consumption(price=0.117, quantity=1000, currency=foreign)
        move = self._bill(consumption)
        self.assertAlmostEqual(move.amount_untaxed, 585.0)

    def test_close_prices_are_not_merged(self):
        self.service.taxes_id = False
        self.env.ref("product.decimal_price").digits = 4
        consumptions = self._create_consumption(price=1.001, quantity=1000)
        consumptions |= self._create_consumption(price=1.004, quantity=1000)
        move = self._bill(consumptions, group_invoice="partner", group_service=True)
        self.assertEqual(len(move.invoice_line_ids), 2)
        self.assertAlmostEqual(move.amount_untaxed, 2005.0)

    def test_fiscal_position_maps_tax_and_account(self):
        position, tax_0, income_mapped = self._create_fiscal_position()
        self.customer.property_account_position_id = position
        move = self._bill(self._create_consumption())
        self.assertEqual(move.fiscal_position_id, position)
        self.assertEqual(move.invoice_line_ids.tax_ids, tax_0)
        self.assertEqual(move.invoice_line_ids.account_id, income_mapped)
        self.assertEqual(move.amount_total, 100.0)

    def test_price_included_tax_keeps_the_base(self):
        self.tax_21.price_include_override = "tax_included"
        position, tax_0, _income = self._create_fiscal_position()
        self.customer.property_account_position_id = position
        move = self._bill(self._create_consumption(price=121.0))
        self.assertEqual(move.invoice_line_ids.tax_ids, tax_0)
        self.assertAlmostEqual(move.amount_total, 100.0)

    def test_without_fiscal_position(self):
        move = self._bill(self._create_consumption())
        self.assertEqual(move.invoice_line_ids.tax_ids, self.tax_21)
        self.assertEqual(move.invoice_line_ids.account_id, self.income)
        self.assertEqual(move.amount_total, 121.0)
