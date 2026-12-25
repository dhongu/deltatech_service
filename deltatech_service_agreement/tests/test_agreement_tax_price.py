# ©  2026 Deltatech
# See README.rst file on addons root folder for license details

from dateutil.relativedelta import relativedelta

from odoo import fields
from odoo.tests import tagged

from .test_agreement_multicompany import AgreementMultiCompanyCommon
from .test_agreement_p2 import AgreementP2Common


class AgreementTaxPriceCommon(AgreementP2Common):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tax_21 = cls.company_data["default_tax_sale"].copy({"name": "VAT 21%", "amount": 21.0})
        cls.service_product.taxes_id = cls.tax_21
        cls.other_partner = cls.env["res.partner"].create({"name": "Domestic customer"})

    @classmethod
    def _create_fiscal_position(cls, source_taxes, amount=0.0, account_map=None, **tax_vals):
        position = cls.env["account.fiscal.position"].create(
            {
                "name": f"Mapped {amount}",
                "account_ids": [
                    (0, 0, {"account_src_id": source.id, "account_dest_id": dest.id})
                    for source, dest in (account_map or {}).items()
                ],
            }
        )
        tax = cls.tax_21.copy(
            {
                "name": f"Mapped {amount}",
                "amount": amount,
                "fiscal_position_ids": [(6, 0, position.ids)],
                "original_tax_ids": [(6, 0, source_taxes.ids)],
                **tax_vals,
            }
        )
        return position, tax

    def _bill(self, consumptions, journal=None, **vals):
        wizard = (
            self.env["service.billing"]
            .with_context(active_ids=consumptions.ids)
            .create({"company_id": self.env.company.id, "journal_id": (journal or self.journal).id, **vals})
        )
        return self.env["account.move"].search(wizard.do_billing()["domain"])

    def _previous_period(self, months):
        date_start = self.period.date_start - relativedelta(months=months)
        return self.env["service.date.range"].create(
            {
                "name": f"Tax price -{months}",
                "date_start": date_start,
                "date_end": date_start + relativedelta(months=1, days=-1),
            }
        )


@tagged("post_install", "-at_install")
class TestAgreementFiscalPosition(AgreementTaxPriceCommon):
    """#241: taxa si contul de venit trec prin pozitia fiscala a clientului."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.income = cls.company_data["default_account_revenue"]
        cls.income_mapped = cls.income.copy({"name": "Mapped revenue"})
        cls.position, cls.tax_0 = cls._create_fiscal_position(cls.tax_21, account_map={cls.income: cls.income_mapped})
        cls.partner.property_account_position_id = cls.position

    def test_mapped_tax_and_income_account(self):
        agreement = self._create_agreement("FP-1")
        move = self._bill(self._consumption(agreement, 1))
        line = move.invoice_line_ids
        self.assertEqual(move.fiscal_position_id, self.position)
        self.assertEqual(line.tax_ids, self.tax_0)
        self.assertEqual(line.account_id, self.income_mapped)
        self.assertEqual(move.amount_untaxed, 100.0)
        self.assertEqual(move.amount_tax, 0.0)

    def test_customer_without_fiscal_position_keeps_product_values(self):
        agreement = self._create_agreement("FP-2")
        agreement.partner_id = self.other_partner
        move = self._bill(self._consumption(agreement, 1))
        self.assertFalse(move.fiscal_position_id)
        self.assertEqual(move.invoice_line_ids.tax_ids, self.tax_21)
        self.assertEqual(move.invoice_line_ids.account_id, self.income)
        self.assertEqual(move.amount_tax, 21.0)

    def test_two_customers_billed_together(self):
        mapped = self._create_agreement("FP-3")
        plain = self._create_agreement("FP-4")
        plain.partner_id = self.other_partner
        moves = self._bill(
            self._consumption(mapped, 1) | self._consumption(plain, 1), group_invoice="partner", group_service=True
        )
        self.assertEqual(moves.filtered(lambda m: m.partner_id == self.partner).amount_tax, 0.0)
        self.assertEqual(moves.filtered(lambda m: m.partner_id == self.other_partner).amount_tax, 21.0)

    def test_product_without_taxes(self):
        self.service_product.taxes_id = False
        agreement = self._create_agreement("FP-5")
        move = self._bill(self._consumption(agreement, 1))
        self.assertFalse(move.invoice_line_ids.tax_ids)
        self.assertEqual(move.invoice_line_ids.account_id, self.income_mapped)
        self.assertEqual(move.amount_total, 100.0)

    def test_foreign_currency_invoice(self):
        eur = self.setup_other_currency("EUR", rates=[("1900-01-01", 2.0)])
        journal = self.journal.copy({"name": "Sales EUR", "code": "FPEUR", "currency_id": eur.id})
        agreement = self._create_agreement("FP-6")
        move = self._bill(self._consumption(agreement, 1), journal=journal)
        self.assertEqual(move.currency_id, eur)
        self.assertEqual(move.invoice_line_ids.tax_ids, self.tax_0)
        self.assertEqual(move.amount_total, 200.0)
        self.assertEqual(move.amount_total_signed, 100.0)

    def test_price_included_tax_keeps_the_base(self):
        """121 cu TVA inclus devine 100 la clientul cu taxa 0%, ca la o vanzare."""
        tax_included = self.tax_21.copy({"name": "VAT 21% incl", "price_include_override": "tax_included"})
        self.tax_0.original_tax_ids = [(4, tax_included.id)]
        self.service_product.taxes_id = tax_included
        agreement = self._create_agreement("FP-7", price=121.0)
        move = self._bill(self._consumption(agreement, 1))
        self.assertEqual(move.invoice_line_ids.tax_ids, self.tax_0)
        self.assertAlmostEqual(move.amount_untaxed, 100.0)
        self.assertAlmostEqual(move.amount_total, 100.0)

    def _correct(self, agreement):
        """Factureaza o corectie de -1 in perioada curenta."""
        return self._bill(self._consumption(agreement, -1))

    def _original(self, agreement):
        consumption = self._consumption(agreement, 1)
        consumption.service_period_id = self._previous_period(1)
        move = self._bill(consumption)
        move.action_post()
        return move

    def test_correction_keeps_tax_and_account_of_original_invoice(self):
        """O factura emisa inainte de maparea taxelor se corecteaza cu taxa si contul ei."""
        self.partner.property_account_position_id = False
        agreement = self._create_agreement("FP-8")
        original = self._original(agreement)
        self.assertEqual(original.amount_tax, 21.0)
        self.partner.property_account_position_id = self.position
        move = self._correct(agreement)
        self.assertEqual(move.move_type, "out_refund")
        self.assertEqual(move.invoice_line_ids.tax_ids, self.tax_21)
        self.assertEqual(move.invoice_line_ids.account_id, self.income)
        self.assertEqual(move.amount_total, 121.0)

    def test_correction_of_mapped_price_included_invoice(self):
        tax_included = self.tax_21.copy({"name": "VAT 21% incl", "price_include_override": "tax_included"})
        self.tax_0.original_tax_ids = [(4, tax_included.id)]
        self.service_product.taxes_id = tax_included
        agreement = self._create_agreement("FP-9", price=121.0)
        original = self._original(agreement)
        move = self._correct(agreement)
        self.assertEqual(move.invoice_line_ids.tax_ids, self.tax_0)
        self.assertEqual(move.invoice_line_ids.account_id, self.income_mapped)
        self.assertAlmostEqual(move.amount_total, original.amount_total)

    def test_correction_price_included_after_rate_change(self):
        """Cota s-a schimbat intre timp: pretul corectiei ramane cel facturat, la cota initiala."""
        self.partner.property_account_position_id = False
        tax_19 = self.tax_21.copy({"name": "VAT 19% incl", "amount": 19.0, "price_include_override": "tax_included"})
        self.service_product.taxes_id = tax_19
        agreement = self._create_agreement("FP-10", price=119.0)
        self._original(agreement)
        self.service_product.taxes_id = self.tax_21.copy(
            {"name": "VAT 21% incl", "price_include_override": "tax_included"}
        )
        move = self._correct(agreement)
        self.assertEqual(move.invoice_line_ids.tax_ids, tax_19)
        self.assertAlmostEqual(move.amount_total, 119.0)
        self.assertAlmostEqual(move.amount_untaxed, 100.0)

    def test_correction_of_mapped_invoice_after_rate_change(self):
        """119 cu 19% inclus, facturat 100 la clientul cu 0%: corectia ramane 100 si dupa trecerea la 21%."""
        included = {"price_include_override": "tax_included"}
        tax_19 = self.tax_21.copy({"name": "VAT 19% incl", "amount": 19.0, **included})
        tax_21 = self.tax_21.copy({"name": "VAT 21% incl", **included})
        self.tax_0.original_tax_ids = [(4, tax_19.id), (4, tax_21.id)]
        self.service_product.taxes_id = tax_19
        agreement = self._create_agreement("FP-11", price=119.0)
        self.assertAlmostEqual(self._original(agreement).amount_total, 100.0)
        self.service_product.taxes_id = tax_21
        self.assertAlmostEqual(self._correct(agreement).amount_total, 100.0)

    def test_correction_with_changed_price_uses_the_new_price(self):
        agreement = self._create_agreement("FP-12")
        self._original(agreement)
        move = self._bill(self._consumption(agreement, -1, price_unit=40.0))
        self.assertEqual(move.invoice_line_ids.tax_ids, self.tax_0)
        self.assertEqual(move.amount_total, 40.0)

    def test_correction_keeps_the_rate_of_original_invoice(self):
        """Pretul in valuta se corecteaza la cursul operatiunii initiale."""
        start = self.period.date_start - relativedelta(months=1)
        eur = self.setup_other_currency("EUR", rates=[("1900-01-01", 0.2), (self.period.date_start, 0.25)])
        agreement = self._create_agreement("FP-13")
        agreement.agreement_line.currency_id = eur
        consumption = self._consumption(agreement, 1)
        consumption.write({"service_period_id": self._previous_period(1).id, "date_invoice": start})
        original = self._bill(consumption)
        original.action_post()
        self.assertEqual(original.amount_untaxed, 500.0)
        self.assertEqual(self._correct(agreement).amount_untaxed, 500.0)


@tagged("post_install", "-at_install")
class TestAgreementUnitPricePrecision(AgreementTaxPriceCommon):
    """#240: pretul unitar isi pastreaza zecimalele, rotunjirea se face pe totalul liniei."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.service_product.taxes_id = False

    def _two_consumptions(self, name, price_1=1.001, price_2=1.004, quantity=1000):
        agreement = self._create_agreement(name, price=price_1)
        line_2 = agreement.agreement_line.copy({"agreement_id": agreement.id, "price_unit": price_2})
        return self._consumption(agreement, quantity) | self._consumption(agreement, quantity, line=line_2)

    def test_three_decimal_prices_are_not_rounded_nor_merged(self):
        for group_service in (True, False):
            with self.subTest(group_service=group_service):
                consumptions = self._two_consumptions(f"PR-1-{group_service}")
                move = self._bill(consumptions, group_service=group_service)
                self.assertEqual(sorted(move.invoice_line_ids.mapped("price_unit")), [1.001, 1.004])
                self.assertEqual(move.amount_untaxed, 2005.0)
                self.assertEqual(sum(consumptions.mapped("revenues")), 2005.0)

    def test_equal_three_decimal_prices_are_merged(self):
        move = self._bill(self._two_consumptions("PR-2", price_2=1.001), group_service=True)
        self.assertEqual(len(move.invoice_line_ids), 1)
        self.assertEqual(move.invoice_line_ids.quantity, 2000)
        self.assertEqual(move.amount_untaxed, 2002.0)

    def test_line_total_is_rounded_to_currency(self):
        agreement = self._create_agreement("PR-3", price=1.005)
        move = self._bill(self._consumption(agreement, 3))
        # 3 x 1,005 = 3,015 -> 3,02
        self.assertEqual(move.invoice_line_ids.price_subtotal, 3.02)

    def test_foreign_currency_keeps_converted_price(self):
        """1 EUR = 4,9765: 1000 x 1,001 x 4,9765 = 4981,4765 -> 4981,48, nu 1000 x 4,98."""
        # cu "Round per Tax" totalul s-ar rotunji global: 9977,88
        self.env.company.tax_calculation_rounding_method = "round_per_line"
        eur = self.setup_other_currency("EUR", rates=[("1900-01-01", 1 / 4.9765)])
        for group_service in (True, False):
            with self.subTest(group_service=group_service):
                consumptions = self._two_consumptions(f"PR-4-{group_service}")
                consumptions.currency_id = eur
                move = self._bill(consumptions, group_service=group_service)
                self.assertEqual(move.currency_id, self.env.company.currency_id)
                self.assertEqual(len(move.invoice_line_ids), 2)
                self.assertEqual(sorted(move.invoice_line_ids.mapped("price_subtotal")), [4981.48, 4996.41])
                self.assertAlmostEqual(move.amount_untaxed, 9977.89)
                self.assertAlmostEqual(sum(consumptions.mapped("revenues")), 9977.89)

    def test_list_price_conversion_keeps_service_price_digits(self):
        """Pretul 0 in contract ia pretul de lista, cu zecimalele "Service Price"."""
        eur = self.setup_other_currency("EUR", rates=[("1900-01-01", 1 / 4.9765)])
        self.service_product.list_price = 1.0
        agreement = self._create_agreement("PR-5", price=0.0)
        agreement.agreement_line.currency_id = eur
        consumption = agreement.agreement_line.do_billing_preparation(self.period)
        # 1 / 4,9765 = 0,200944...
        self.assertEqual(consumption.price_unit, 0.201)

    def test_issued_invoice_is_not_changed(self):
        agreement = self._create_agreement("PR-6", price=1.001)
        first = self._consumption(agreement, 1000)
        first.service_period_id = self._previous_period(1)
        issued = self._bill(first)
        # factura emisa cu pretul rotunjit de versiunea veche
        issued.invoice_line_ids.price_unit = 1.0
        issued.action_post()
        move = self._bill(self._consumption(agreement, 1000))
        self.assertEqual(move.amount_untaxed, 1001.0)
        self.assertEqual(issued.amount_untaxed, 1000.0)
        self.assertEqual(issued.invoice_line_ids.price_unit, 1.0)

    def test_correction_of_invoice_issued_with_rounded_price(self):
        """Corectia integrala a unei facturi vechi nu depaseste valoarea ei."""
        agreement = self._create_agreement("PR-7", price=1.001)
        first = self._consumption(agreement, 1000)
        first.service_period_id = self._previous_period(1)
        issued = self._bill(first)
        issued.invoice_line_ids.price_unit = 1.0
        issued.action_post()
        move = self._bill(self._consumption(agreement, -1000))
        self.assertEqual(move.move_type, "out_refund")
        self.assertEqual(move.amount_untaxed, 1000.0)


@tagged("post_install", "-at_install")
class TestAgreementFiscalPositionMultiCompany(AgreementMultiCompanyCommon):
    """#241: pozitia fiscala, taxa si contul sunt cele ale companiei care factureaza."""

    def test_fiscal_position_of_billing_company(self):
        company_b = self.company_b
        tax_b = self.company_b_data["default_tax_sale"]
        income_b = self.company_b_data["default_account_revenue"]
        income_mapped = income_b.copy({"name": "Mapped revenue B"})
        position = (
            self.env["account.fiscal.position"]
            .with_company(company_b)
            .create(
                {
                    "name": "Position B",
                    "company_id": company_b.id,
                    "account_ids": [
                        (0, 0, {"account_src_id": income_b.id, "account_dest_id": income_mapped.id}),
                    ],
                }
            )
        )
        tax_0 = tax_b.copy(
            {
                "name": "Mapped B 0%",
                "amount": 0.0,
                "fiscal_position_ids": [(6, 0, position.ids)],
                "original_tax_ids": [(6, 0, tax_b.ids)],
            }
        )
        # pozitia e pusa pe client doar in compania B; utilizatorul are implicit compania A
        self.partner.with_company(company_b).property_account_position_id = position

        invoice_b = self._bill(self._create_consumption(self.agreement_b), company_b, self.journal_b)
        self.assertEqual(invoice_b.fiscal_position_id, position)
        self.assertEqual(invoice_b.invoice_line_ids.tax_ids, tax_0)
        self.assertEqual(invoice_b.invoice_line_ids.account_id, income_mapped)

        # taxele produsului sunt filtrate pe companiile utilizatorului: alta cerere, alt cache
        self.env.invalidate_all()
        invoice_a = self._bill(self._create_consumption(self.agreement_a), self.company_a, self.journal_a)
        self.assertFalse(invoice_a.fiscal_position_id)
        self.assertEqual(invoice_a.invoice_line_ids.tax_ids, self.company_data["default_tax_sale"])
        self.assertEqual(invoice_a.invoice_date, fields.Date.today())
