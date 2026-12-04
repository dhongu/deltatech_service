# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Captura fișei consultant (RO): modulul de compatibilitate nu are ecrane proprii, deci singurul ecran
# al fluxului este fișa lui din Aplicații, cu dependența de deltatech_service_agreement.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_service,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_service:TestServiceScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


@tagged("-at_install", "post_install", "fise_screenshots")
class TestServiceScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_service"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.env = cls.env(su=True)
        cls.prepare_ro_company(name="Demo Service Imprimante SRL")
        env = cls.env
        company = env.company
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id, "tz": "Europe/Bucharest"})
        cls.module = env["ir.module.module"].search([("name", "=", "deltatech_service")], limit=1)
        env.flush_all()

    def test_capture_fise(self):
        act = self.env.ref("base.open_module_tree").id
        menu = self.env.ref("base.menu_management").id
        self.capture_screenshots(
            [
                {
                    "url": f"id={self.module.id}&action={act}&menu_id={menu}&model=ir.module.module&view_type=form",
                    "name": "01_modul_instalat.png",
                    "wait": ".o_form_view",
                    # butoanele Actualizează / Dezinstalează arată că modulul e instalat
                    "highlight": ["button[name='button_immediate_upgrade']"],
                }
            ]
        )
