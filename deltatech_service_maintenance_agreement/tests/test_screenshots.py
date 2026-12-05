# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa consultant (RO) și pentru readme/USAGE.md (EN), plus GIF-ul demo.
#
# Seed: compania „Demo Service Imprimante SRL” are două tipuri de contract: „Închiriere cu
# consumabile”, care permite livrări nefacturabile, și „Service la cerere”, care nu le permite.
# Multifuncționalul MF-0231 de la Tipografia Nord SRL e pe contractul CTR/0012 (închiriere), iar
# imprimanta PR-0115 de la Birouri Centrale SA pe CTR/0015 (la cerere). Fluxul: sesizarea de defect
# și cea de livrare toner preiau contractul din echipament; livrarea nefacturabilă se pregătește
# doar pe contractul care o permite; comanda de service primește același contract.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_service_maintenance_agreement,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_service_maintenance_agreement:TestMaintenanceAgreementScreenshots \
#       --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

MAINT = "deltatech_service_maintenance"

# afișează coloana opțională „Contract” în lista sesizărilor și ascunde coloanele goale în demo
SHOW_AGREEMENT_COLUMN = """
(async () => {
    const wait = (ms) => new Promise((r) => setTimeout(r, ms));
    for (let i = 0; i < 40 && !document.querySelector('.o_optional_columns_dropdown_toggle'); i++) {
        await wait(250);
    }
    document.querySelector('.o_optional_columns_dropdown_toggle').click();
    for (let i = 0; i < 40 && !document.querySelector(".o-dropdown--menu input[name='agreement_id']"); i++) {
        await wait(250);
    }
    const show = ['agreement_id'];
    const hide = ['type'];
    for (const name of [...show, ...hide]) {
        const input = document.querySelector(`.o-dropdown--menu input[name='${name}']`);
        if (input && input.checked !== show.includes(name)) { input.click(); await wait(300); }
    }
    document.querySelector('.o_list_view .o_list_table').click();
    await wait(400);
})()
"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestMaintenanceAgreementScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_service_maintenance_agreement"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        # tooling-ul de capturi trăiește în suita deltatech și poate lipsi din CI-ul acestui repo
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.env = cls.env(su=True)
        cls.prepare_ro_company(name="Demo Service Imprimante SRL")
        env = cls.env
        company = env.company
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id, "tz": "Europe/Bucharest"})
        admin.partner_id.name = "Andrei Popescu"
        groups = ["deltatech_service_base.group_service_manager", "stock.group_stock_user"]
        admin.group_ids = [Command.link(env.ref(xmlid).id) for xmlid in groups]

        cls.technician = env["res.users"].create(
            {
                "name": "Mihai Ionescu",
                "login": "mihai.ionescu.demo",
                "company_id": company.id,
                "company_ids": [Command.set(company.ids)],
                "group_ids": [
                    Command.link(env.ref("base.group_user").id),
                    Command.link(env.ref("deltatech_service_base.group_service_user").id),
                ],
            }
        )

        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.name = "Depozit Suceava"
        warehouse.view_location_id.name = "DS"
        warehouse.lot_stock_id.name = "Stoc"
        cls.out_type = warehouse.out_type_id
        cls.out_type.name = "Livrări"
        cls.out_type.sequence_id.prefix = "DS/OUT/"
        env["ir.config_parameter"].set_str("service.picking_type_for_service", str(cls.out_type.id))

        Product = env["product.product"]
        cls.toner = Product.create(
            {"name": "Toner Canon C-EXV50", "default_code": "C-EXV50", "is_storable": True, "standard_price": 210.0}
        )
        cls.fuser = Product.create(
            {"name": "Cuptor (fuser) Canon iR1643", "default_code": "FM1-T521", "is_storable": True}
        )
        rent = Product.create({"name": "Chirie multifuncțional", "type": "service", "list_price": 350.0})
        env["stock.quant"]._update_available_quantity(cls.toner, warehouse.lot_stock_id, 10.0)

        # --- tipuri de contract și contracte -----------------------------------------------------------
        journal = env["account.journal"].search([("type", "=", "sale"), ("company_id", "=", company.id)], limit=1)
        AgreementType = env["service.agreement.type"]
        cls.type_rent = AgreementType.create(
            {"name": "Închiriere cu consumabile", "journal_id": journal.id, "permits_pickings": True}
        )
        cls.type_on_call = AgreementType.create(
            {"name": "Service la cerere", "journal_id": journal.id, "permits_pickings": False}
        )
        cycle = env.ref("deltatech_service_agreement.cycle_monthly")
        Partner = env["res.partner"]
        ro = env.ref("base.ro").id
        cls.customer = Partner.create(
            {
                "name": "Tipografia Nord SRL",
                # în 20.0 `is_company` e calculat (entitate comercială + CUI)
                "vat": "RO11123319",
                "street": "Str. Ștefan cel Mare 12",
                "city": "Suceava",
                "country_id": ro,
            }
        )
        cls.workpoint = Partner.create(
            {
                "name": "Punct de lucru Fălticeni",
                "parent_id": cls.customer.id,
                "type": "delivery",
                "street": "Str. Sucevei 40",
                "city": "Fălticeni",
                "country_id": ro,
            }
        )
        cls.contact = Partner.create(
            {"name": "Elena Rusu", "parent_id": cls.customer.id, "phone": "0745 100 200", "type": "contact"}
        )
        cls.customer_2 = Partner.create(
            {"name": "Birouri Centrale SA", "vat": "RO14399840", "city": "Iași", "country_id": ro}
        )

        ron = env.ref("base.RON")

        def agreement(name, partner, agreement_type):
            record = env["service.agreement"].create(
                {
                    "name": name,
                    "partner_id": partner.id,
                    "type_id": agreement_type.id,
                    "cycle_id": cycle.id,
                    "company_id": company.id,
                    "currency_id": ron.id,
                    "agreement_line": [
                        Command.create(
                            {
                                "product_id": rent.id,
                                "quantity": 1,
                                "price_unit": 350.0,
                                "uom_id": rent.uom_id.id,
                                "currency_id": ron.id,
                            }
                        )
                    ],
                }
            )
            record.contract_open()
            return record

        cls.agreement = agreement("CTR/0012", cls.customer, cls.type_rent)
        cls.agreement_2 = agreement("CTR/0015", cls.customer_2, cls.type_on_call)

        Equipment = env["service.equipment"]
        cls.equipment = Equipment.create(
            {
                "name": "MF-0231",
                "serial_no": "2KX04315",
                "partner_id": cls.customer.id,
                "address_id": cls.workpoint.id,
                "contact_id": cls.contact.id,
                "technician_user_id": cls.technician.id,
                "agreement_id": cls.agreement.id,
            }
        )
        cls.equipment_2 = Equipment.create(
            {
                "name": "PR-0115",
                "serial_no": "PHB4K2201",
                "partner_id": cls.customer_2.id,
                "technician_user_id": cls.technician.id,
                "agreement_id": cls.agreement_2.id,
            }
        )

        for name in ("sequence_notification", "sequence_order"):
            env.ref(f"{MAINT}.{name}").number_next_actual = 1

        # --- sesizări, create din echipament (valorile implicite vin din echipament) ------------------
        Notification = env["service.notification"]
        cls.notif_defect = Notification.with_context(**cls.equipment.get_context_default()).create(
            {
                "user_id": cls.technician.id,
                "category": "defect_finding",
                "priority": "3",
                "subject": "Blocaj hârtie la ieșire",
                "description": "Hârtia se blochează la ieșire, iar copiile au pete gri pe margine.",
                "item_ids": [
                    Command.create(
                        {
                            "product_id": cls.fuser.id,
                            "name": cls.fuser.name,
                            "quantity": 1,
                            "product_uom": cls.fuser.uom_id.id,
                        }
                    )
                ],
            }
        )
        cls.notif_delivery = Notification.with_context(**cls.equipment.get_context_default()).create(
            {
                "user_id": cls.technician.id,
                "category": "delivery",
                "priority": "2",
                "subject": "Toner pentru luna următoare",
                "item_ids": [
                    Command.create(
                        {
                            "product_id": cls.toner.id,
                            "name": cls.toner.name,
                            "quantity": 2,
                            "product_uom": cls.toner.uom_id.id,
                        }
                    )
                ],
            }
        )
        cls.notif_delivery_2 = Notification.with_context(**cls.equipment_2.get_context_default()).create(
            {
                "user_id": cls.technician.id,
                "category": "delivery",
                "priority": "2",
                "subject": "Toner imprimantă etaj 2",
                "item_ids": [
                    Command.create(
                        {
                            "product_id": cls.toner.id,
                            "name": cls.toner.name,
                            "quantity": 1,
                            "product_uom": cls.toner.uom_id.id,
                        }
                    )
                ],
            }
        )
        cls.order_type = env["service.order.type"].create({"name": "Intervenție la client", "category": "cor"})
        env.flush_all()

    # --- pașii fluxului, executați între capturi ---------------------------------------------------

    def _create_delivery(self):
        action = self.notif_delivery.new_delivery_button()
        picking = self.env["stock.picking"].with_context(**action["context"]).create({})
        picking.action_confirm()
        return picking

    def _create_order(self):
        notification = self.notif_defect.with_context(no_message=True)
        notification.action_assign()
        notification.action_start()
        action = notification.action_order()
        return self.env["service.order"].with_context(**action["context"]).create({"type_id": self.order_type.id})

    # --- capturi ----------------------------------------------------------------------------------

    def _ref(self, xmlid):
        return self.env.ref(xmlid).id

    def _url(self, record, action, menu):
        return (
            f"id={record.id}&action={self._ref(action)}&menu_id={self._ref(menu)}&model={record._name}&view_type=form"
        )

    def _notification_url(self, record):
        return self._url(record, f"{MAINT}.action_service_notification", f"{MAINT}.menu_service_notification")

    def _shots_config(self):
        return [
            {
                "url": self._url(
                    self.type_rent,
                    "deltatech_service_agreement.action_service_agreement_type",
                    "deltatech_service_agreement.menu_service_agreement_type",
                ),
                "name": "01_tip_contract_livrari.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='permits_pickings']"],
            },
            {
                "url": self._url(
                    self.equipment,
                    "deltatech_service_equipment_base.action_service_equipment",
                    "deltatech_service_equipment_base.menu_service_equipment",
                ),
                "name": "02_echipament_contract.png",
                "wait": ".o_form_view",
                "highlight": [
                    "div[name='agreement_id']",
                    "div[name='address_id']",
                    "div[name='contact_id']",
                    "button[name='notification_button']",
                ],
            },
        ]

    def _shots_notifications(self):
        return [
            {
                "url": self._notification_url(self.notif_defect),
                "name": "03_sesizare_contract.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='equipment_id']", "div[name='agreement_id']", "div[name='address_id']"],
            },
            {
                "url": f"action={self._ref(f'{MAINT}.action_service_notification')}"
                f"&menu_id={self._ref(f'{MAINT}.menu_service_notification')}"
                "&model=service.notification&view_type=list",
                "name": "04_sesizari_coloana_contract.png",
                "wait": ".o_list_view",
                "eval": SHOW_AGREEMENT_COLUMN,
                "eval_wait": 1500,
                "highlight": ["td[name='agreement_id']"],
            },
            {
                "url": self._notification_url(self.notif_delivery),
                "name": "05_sesizare_livrare.png",
                "wait": ".o_form_view",
                "highlight": ["button[name='new_delivery_button']", "div[name='category']", "div[name='agreement_id']"],
            },
        ]

    def _shots_delivery(self, picking):
        return [
            {
                "url": self._url(picking, "stock.action_picking_tree_all", "stock.menu_stock_root"),
                "name": "06_livrare_nefacturabila.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='partner_id']", "div[name='origin']", "div[name='notification_id']"],
            },
            {
                "url": self._notification_url(self.notif_delivery),
                "name": "07_sesizare_cu_livrare.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='piking_id']"],
            },
            {
                "url": self._notification_url(self.notif_delivery_2),
                "name": "08_sesizare_fara_livrare.png",
                "wait": ".o_form_view",
                "highlight": [".o_statusbar_buttons", "div[name='category']", "div[name='agreement_id']"],
            },
        ]

    def _shots_order(self, order):
        return [
            {
                "url": self._url(order, f"{MAINT}.action_service_order", f"{MAINT}.menu_service_order"),
                "name": "09_comanda_contract.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='notification_id']", "div[name='agreement_id']"],
            },
        ]

    def _capture_flow(self, lang):
        kwargs = {"lang": lang} if lang != "ro_RO" else {}
        self.out_type.sequence_id.number_next_actual = 1
        self.env.ref(f"{MAINT}.sequence_order").number_next_actual = 1
        self.capture_screenshots(self._shots_config() + self._shots_notifications(), **kwargs)
        picking = self._create_delivery()
        self.capture_screenshots(self._shots_delivery(picking), **kwargs)
        order = self._create_order()
        self.capture_screenshots(self._shots_order(order), **kwargs)

    def test_capture_fise(self):
        self._capture_flow("ro_RO")

    def test_capture_usage(self):
        self._capture_flow("en_US")

    # --- GIF demo -------------------------------------------------------------------------------

    def _gif_steps(self):
        return [
            {
                "goto": self._url(
                    self.equipment,
                    "deltatech_service_equipment_base.action_service_equipment",
                    "deltatech_service_equipment_base.menu_service_equipment",
                ),
                "wait": ".o_form_view",
            },
            {
                "caption": {
                    "ro_RO": "Echipamentul este pe un contract de service",
                    "en_US": "The equipment is covered by a service agreement",
                },
                "move": "div[name='agreement_id']",
                "hold": 2500,
            },
            {
                "goto": self._notification_url(self.notif_delivery),
                "wait": ".o_form_view",
                "caption": {
                    "ro_RO": "Sesizarea preia contractul din echipament",
                    "en_US": "The notification takes the agreement from the equipment",
                },
                "move": "div[name='agreement_id']",
                "hold": 2500,
            },
            {
                "caption": {
                    "ro_RO": "Contractul permite livrări nefacturabile",
                    "en_US": "The agreement type allows non-billable deliveries",
                },
                "move": "button[name='new_delivery_button']",
                "hold": 1500,
            },
            {
                "click": "button[name='new_delivery_button']",
                "wait_after": ".o_form_view div[name='move_ids']",
                "caption": {
                    "ro_RO": "Livrarea se pregătește din sesizare",
                    "en_US": "The delivery is prepared from the notification",
                },
                "hold": 3000,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        # pagina de Apps a suitei e în engleză -> static/description/en/demo.gif
        self.capture_gif(self._gif_steps(), lang="en_US", viewport=(1600, 820))
