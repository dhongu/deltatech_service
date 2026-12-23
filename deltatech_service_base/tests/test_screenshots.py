# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa consultant (RO) și pentru readme/USAGE.md (EN), plus GIF-ul demo.
# Flux: cicluri -> ciclu nou fără unitate (refuzat) -> intervale de date -> generare lunară.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_service_base,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import unittest

from odoo import fields
from odoo.tests import HttpCase, tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


@tagged("-at_install", "post_install", "fise_screenshots")
class TestServiceBaseScreenshots(ScreenshotCase or HttpCase):
    screenshots_module = "deltatech_service_base"

    @classmethod
    def setUpClass(cls):
        # tooling-ul de capturi trăiește în suita deltatech și poate lipsi din CI-ul acestui repo
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.env = cls.env(su=True)
        cls.prepare_ro_company(name="Servicii IT Demo SRL")
        # pe o bază încărcată doar cu ro_RO, en_US e inactivă și capturile EN ar ieși în română
        cls.env["res.lang"]._activate_lang("en_US")
        cls.activate_ro_lang()
        for name, name_ro, value, unit in (
            ("Monthly", "Lunar", 1, "month"),
            ("Quarterly", "Trimestrial", 3, "month"),
            ("Yearly", "Anual", 1, "year"),
        ):
            cycle = cls.env["service.cycle"].create({"name": name, "value": value, "unit": unit})
            cycle.with_context(lang="ro_RO").name = name_ro
        year = fields.Date.today().year
        cls.env["service.date.range"].create(
            {"name": f"{year}/01", "date_start": f"{year}-01-01", "date_end": f"{year}-01-31"}
        )

    def _url(self, action, menu, model, view="list"):
        action = self.env.ref(f"deltatech_service_base.{action}").id
        menu = self.env.ref(f"deltatech_service_base.{menu}").id
        return f"action={action}&menu_id={menu}&model={model}&view_type={view}"

    def _new_cycle_js(self, name):
        return """async () => {
            const set = (field, value) => {
                const input = document.querySelector(`div[name='${field}'] input`);
                input.value = value;
                input.dispatchEvent(new Event('input', {bubbles: true}));
                input.dispatchEvent(new Event('change', {bubbles: true}));
            };
            set('name', '__NAME__');
            set('value', '6');
            await new Promise((r) => setTimeout(r, 300));
            document.querySelector('.o_form_button_save').click();
        }""".replace("__NAME__", name)

    def _shots(self):
        cycles = self._url("action_service_cycle", "menu_service_cycle", "service.cycle")
        ranges = self._url("action_service_data_range", "menu_service_data_range", "service.date.range")
        new_cycle = self._url("action_service_cycle", "menu_service_cycle", "service.cycle", "form")
        return [
            {"url": cycles, "name": "01_cicluri.png", "wait": ".o_list_view", "highlight": ".o_list_button_add"},
            {
                "url": new_cycle,
                "name": "02_ciclu_fara_unitate.png",
                "wait": ".o_form_view",
                "eval": {"ro_RO": self._new_cycle_js("Semestrial"), "en_US": self._new_cycle_js("Half-yearly")},
                "eval_wait": 1500,
            },
            {
                "url": ranges,
                "name": "03_actiune_generare.png",
                "wait": ".o_list_view",
                "eval": """async () => {
                    document.querySelector('.o_data_row .o_list_record_selector input').click();
                    await new Promise((r) => setTimeout(r, 600));
                    const buttons = [...document.querySelectorAll('.o_control_panel button')];
                    buttons.find((b) => /Ac[tț]iuni|Actions/.test(b.textContent)).click();
                }""",
            },
        ]

    def _shots_generated(self):
        self.env["service.date.range"].generate_date_range()
        ranges = self._url("action_service_data_range", "menu_service_data_range", "service.date.range")
        return [{"url": ranges, "name": "04_intervale_generate.png", "wait": ".o_list_view"}]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), hide_systray=True)
        self.capture_screenshots(self._shots_generated(), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US", hide_systray=True)
        self.capture_screenshots(self._shots_generated(), lang="en_US", hide_systray=True)

    def test_capture_gif(self):
        cycles = self._url("action_service_cycle", "menu_service_cycle", "service.cycle")
        ranges = self._url("action_service_data_range", "menu_service_data_range", "service.date.range")
        self.capture_gif(
            [
                {"goto": cycles, "wait": ".o_list_view", "caption": "Billing cycles", "hold": 1500},
                {"click": ".o_list_button_add", "wait_after": ".o_form_view", "caption": "Add a new cycle"},
                {"into": "name", "type": "Half-yearly"},
                {"into": "value", "type": "6", "clear": True},
                {"click": ".o_form_button_save", "caption": "The unit of measure is required", "hold": 2000},
                {"goto": ranges, "wait": ".o_list_view", "caption": "Date ranges", "hold": 1500},
                {"click": ".o_data_row .o_list_record_selector input", "caption": "Select a range"},
                {"click": ".o_control_panel .o_cp_action_menus button", "wait_after": ".o-dropdown--menu"},
                {
                    "click": ".o-dropdown--menu :text('Generate Date Range')",
                    "caption": "Generate the monthly ranges",
                    "hold": 2500,
                },
            ],
            lang="en_US",
        )
