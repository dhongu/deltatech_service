# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa consultant (RO) și pentru readme/USAGE.md (EN), plus GIF-ul demo.
# Fluxul: contractul de service al chiriașului -> clădirea cu Chiriaș și Contract ->
# alegerea contractului pe clădire -> butonul Contoare de pe clădire.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_property_agreement,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_property_agreement:TestPropertyAgreementScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# deschide lista derulantă a câmpului Contract de pe clădire
OPEN_AGREEMENT_DROPDOWN = """
(async () => {
    const wait = (ms) => new Promise((r) => setTimeout(r, ms));
    const input = document.querySelector("div[name='agreement_id'] input");
    input.focus();
    input.click();
    await wait(1000);
})()
"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPropertyAgreementScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_property_agreement"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.env = cls.env(su=True)
        cls.prepare_ro_company(name="Demo Administrare Imobile SRL")
        env = cls.env
        # capturile EN cer limba en_US activă (o bază creată cu --load-language=ro_RO o are inactivă)
        env["res.lang"]._activate_lang("en_US")
        company = env.company
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id, "tz": "Europe/Bucharest"})
        admin.partner_id.name = "Andrei Popescu"
        admin.group_ids = [Command.link(env.ref("deltatech_service_base.group_service_manager").id)]

        Partner = env["res.partner"]
        ro = env.ref("base.ro").id
        # în 20.0 is_company e calculat (entitate comercială + CUI): firmele primesc un CUI valid
        owner = Partner.create(
            {"name": "Imobiliara Centru SA", "vat": "RO14399840", "city": "Brașov", "country_id": ro}
        )
        cls.tenant = Partner.create(
            {"name": "Clinica Medica Plus SRL", "vat": "RO18547290", "city": "Brașov", "country_id": ro}
        )
        other_tenant = Partner.create(
            {"name": "Birou Notarial Ionescu", "vat": "RO11123319", "city": "Brașov", "country_id": ro}
        )

        journal = env["account.journal"].search([("type", "=", "sale"), ("company_id", "=", company.id)], limit=1)
        agr_type = env["service.agreement.type"].create({"name": "Închiriere spații", "journal_id": journal.id})
        cycle = env.ref("deltatech_service_agreement.cycle_monthly")
        ron = env.ref("base.RON")
        Agreement = env["service.agreement"]
        vals = {
            "company_id": company.id,
            "type_id": agr_type.id,
            "cycle_id": cycle.id,
            "currency_id": ron.id,
            "user_id": admin.id,
        }
        cls.agreement = Agreement.create(
            dict(vals, name="CTR-2026-014", partner_id=cls.tenant.id, description="Închiriere parter, Str. Lungă 12")
        )
        cls.agreement.contract_open()
        other = Agreement.create(
            dict(vals, name="CTR-2026-021", partner_id=other_tenant.id, description="Închiriere etaj 1, Str. Lungă 12")
        )
        other.contract_open()

        # echipamente cu contoare, ca butonul Contoare să aibă ce arăta
        uom_unit = env.ref("uom.product_uom_unit")
        categ = env["service.meter.category"].create({"name": "Utilități", "uom_id": uom_unit.id, "type": "counter"})
        Equipment = env["service.equipment"]
        Meter = env["service.meter"]
        for eq_name, meters in (
            ("Centrală termică parter", ("Gaz parter",)),
            ("Tablou electric parter", ("Energie electrică parter",)),
            ("Tablou electric etaj 1", ("Energie electrică etaj 1",)),
        ):
            eq = Equipment.create({"name": eq_name, "partner_id": owner.id})
            for meter_name in meters:
                Meter.create(
                    {"name": meter_name, "meter_categ_id": categ.id, "equipment_id": eq.id, "uom_id": uom_unit.id}
                )

        cls.building = env["property.building"].create(
            {
                "name": "Clădire birouri Str. Lungă 12",
                "owner_id": owner.id,
                "tenant_id": cls.tenant.id,
                "agreement_id": cls.agreement.id,
                "street": "Str. Lungă 12",
                "city": "Brașov",
                "country_id": ro,
                "asset_number": "C-0012",
            }
        )
        env.flush_all()

    def _ref(self, xmlid):
        return self.env.ref(xmlid).id

    def _agreement_url(self):
        act = self._ref("deltatech_service_agreement.action_service_agreement")
        menu = self._ref("deltatech_service_agreement.menu_service_agreement")
        return f"id={self.agreement.id}&action={act}&menu_id={menu}&model=service.agreement&view_type=form"

    def _building_url(self):
        act = self._ref("deltatech_property.action_property_building")
        menu = self._ref("deltatech_property.menu_property_building")
        return f"id={self.building.id}&action={act}&menu_id={menu}&model=property.building&view_type=form"

    def _shots(self):
        return [
            {
                "url": self._agreement_url(),
                "name": "01_contract_chirias.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='partner_id']"],
            },
            {
                "url": self._building_url(),
                "name": "02_cladire_chirias_contract.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='tenant_id']", "div[name='agreement_id']", "button#meter_button"],
            },
            {
                "url": self._building_url(),
                "name": "03_alegere_contract.png",
                "wait": ".o_form_view",
                "eval": OPEN_AGREEMENT_DROPDOWN,
                "eval_wait": 1500,
                "highlight": ["div[name='agreement_id']"],
            },
            {
                "url": self._building_url(),
                "name": "04_contoare.png",
                "wait": ".o_form_view",
                "click_btn": "button#meter_button",
                "wait_after": ".o_list_view",
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US")

    # --- GIF demo -------------------------------------------------------------------------------

    def _gif_steps(self):
        return [
            {"goto": self._agreement_url(), "wait": ".o_form_view"},
            {
                "caption": {
                    "ro_RO": "Chiriașul are un contract de service",
                    "en_US": "The tenant has a service agreement",
                },
                "move": "div[name='partner_id']",
                "hold": 2500,
            },
            {
                "goto": self._building_url(),
                "wait": ".o_form_view",
                "caption": {
                    "ro_RO": "Pe clădire se completează chiriașul și contractul",
                    "en_US": "The building shows its tenant and agreement",
                },
                "move": "div[name='tenant_id']",
                "hold": 2500,
            },
            {"move": "div[name='agreement_id']", "hold": 1800},
            {
                "caption": {
                    "ro_RO": "Butonul Contoare deschide lista contoarelor",
                    "en_US": "The Meters button opens the meter list",
                },
                "move": "button#meter_button",
                "click": "button#meter_button",
                "wait_after": ".o_list_view",
                "hold": 3000,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        # EN -> static/description/en/demo.gif (limba paginii de Apps)
        self.capture_gif(self._gif_steps(), lang="en_US", viewport=(1400, 760))
