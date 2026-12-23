# ©  2026 Deltatech
# See README.rst file on addons root folder for license details

from lxml import etree

from odoo.tests import tagged
from odoo.tools import format_date

from .test_agreement_billing_p1 import AgreementBillingCommon


@tagged("post_install", "-at_install")
class TestAgreementUI(AgreementBillingCommon):
    def test_invoice_note_uses_the_user_date_format(self):
        lang = self.env["res.lang"]._activate_lang(self.env.user.lang or "en_US")
        lang.date_format = "%d.%m.%Y"
        agreement = self._create_agreement("UI-DATE")
        consumption = self.env["service.consumption"].create(
            {
                "partner_id": agreement.partner_id.id,
                "service_period_id": self.period.id,
                "agreement_id": agreement.id,
                "agreement_line_id": agreement.agreement_line.id,
                "product_id": agreement.agreement_line.product_id.id,
                "quantity": 1.0,
                "price_unit": 100.0,
                "currency_id": agreement.agreement_line.currency_id.id,
                "date_invoice": self.today,
            }
        )
        wizard = (
            self.env["service.billing"]
            .with_context(active_ids=consumption.ids)
            .create({"company_id": self.env.company.id, "journal_id": self.journal.id})
        )
        wizard.do_billing()
        narration = str(consumption.invoice_id.narration)
        self.assertIn(format_date(self.env, agreement.date_agreement), narration)
        self.assertIn(agreement.date_agreement.strftime("%d.%m.%Y"), narration)
        self.assertNotIn(str(agreement.date_agreement), narration)

    def test_invoice_search_has_one_agreement_filter(self):
        arch = self.env["account.move"].get_view(self.env.ref("account.view_account_invoice_filter").id, "search")
        filters = etree.fromstring(arch["arch"]).xpath("//filter[@name='service']")
        self.assertEqual(len(filters), 1)

    def test_statusbar_shows_only_existing_states(self):
        view = self.env.ref("deltatech_service_agreement.view_service_agreement_form")
        arch = self.env["service.agreement"].get_view(view.id, "form")
        field = etree.fromstring(arch["arch"]).xpath("//header/field[@name='state']")[0]
        states = dict(self.env["service.agreement"]._fields["state"].selection)
        self.assertLessEqual(set(field.get("statusbar_visible").split(",")), set(states))
