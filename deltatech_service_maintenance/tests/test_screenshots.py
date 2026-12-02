# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa consultant (RO) și pentru readme/USAGE.md (EN), plus GIF-ul demo.
#
# Seed: compania „Demo Service Imprimante SRL” repară multifuncționalele clienților. Clientul
# Tipografia Nord SRL anunță că multifuncționalul MF-0231 blochează hârtia: sesizarea NO/… are în
# componente cuptorul (fuser) de schimb, care lipsește din stoc, și tonerul, aflat în stoc, plus
# operațiile de diagnoză și înlocuire. Din sesizare se face comanda de service corectivă, cu
# deplasare, oferta pentru client, livrarea pieselor și procesul-verbal de predare. Separat, o
# garanție pentru același echipament trece prin aprobare și livrarea piesei, care îi scrie costul.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_service_maintenance,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_service_maintenance:TestServiceMaintenanceScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

MODULE = "deltatech_service_maintenance"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestServiceMaintenanceScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = MODULE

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
        groups = [
            "deltatech_service_base.group_service_manager",
            "deltatech_service_base.group_warranty_manager",
            "sales_team.group_sale_salesman",
            "stock.group_stock_user",
        ]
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
                    Command.link(env.ref("deltatech_service_base.group_warranty_user").id),
                ],
            }
        )
        # validarea livrării unei garanții e rezervată grupului „Aprobare”
        cls.approver = env["res.users"].create(
            {
                "name": "Ioana Marin",
                "login": "ioana.marin.demo",
                "company_id": company.id,
                "company_ids": [Command.set(company.ids)],
                "group_ids": [
                    Command.link(env.ref("base.group_user").id),
                    Command.link(env.ref("stock.group_stock_user").id),
                    Command.link(env.ref("deltatech_service_base.group_warranty_user").id),
                    Command.link(env.ref("deltatech_service_base.group_warranty_approve").id),
                ],
            }
        )

        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        stock_location = warehouse.lot_stock_id
        warehouse.name = "Depozit Suceava"
        warehouse.view_location_id.name = "DS"
        warehouse.lot_stock_id.name = "Stoc"
        cls.out_type = warehouse.out_type_id
        cls.out_type.name = "Livrări"
        cls.out_type.sequence_id.prefix = "DS/OUT/"
        set_param = env["ir.config_parameter"].set_param
        set_param("service.picking_type_for_service", str(cls.out_type.id))
        set_param("service.picking_type_for_warranty", str(cls.out_type.id))
        set_param("service.picking_type_for_recondition", str(cls.out_type.id))

        # --- produse: piese de schimb (stocabile) și manopera (serviciu) -----------------------
        Product = env["product.product"]
        cls.fuser = Product.create(
            {
                "name": "Cuptor (fuser) Canon iR1643",
                "default_code": "FM1-T521",
                "alternative_code": "FUSER-1643",
                "is_storable": True,
                "standard_price": 650.0,
                "list_price": 980.0,
            }
        )
        cls.toner = Product.create(
            {
                "name": "Toner Canon C-EXV50",
                "default_code": "C-EXV50",
                "is_storable": True,
                "standard_price": 210.0,
                "list_price": 320.0,
            }
        )
        cls.drum = Product.create(
            {
                "name": "Unitate cilindru Canon C-EXV50",
                "default_code": "C-EXV50-DRUM",
                "is_storable": True,
                "standard_price": 420.0,
                "list_price": 610.0,
            }
        )
        cls.labour = Product.create({"name": "Manoperă service (oră)", "type": "service", "list_price": 180.0})
        Quant = env["stock.quant"]
        Quant._update_available_quantity(cls.toner, stock_location, 6.0)
        Quant._update_available_quantity(cls.drum, stock_location, 3.0)

        # --- configurare --------------------------------------------------------------------------
        cls.work_center = env["service.work.center"].create(
            {
                "name": "Atelier Suceava",
                "location_id": stock_location.id,
                "picking_type_id": cls.out_type.id,
                "costs_hour": 120.0,
            }
        )
        cls.order_type = env["service.order.type"].create(
            {
                "name": "Intervenție la client",
                "category": "cor",
                "with_travel": True,
                "can_delivered": True,
                "can_ordered": True,
            }
        )
        env["service.order.type"].create({"name": "Revizie periodică", "category": "pre", "with_travel": True})
        cls.reason = env["service.order.reason"].create({"name": "Defect mecanic", "code": "DM"})
        env["service.order.reason"].create({"name": "Revizie planificată", "code": "RP"})
        Operation = env["service.operation"]
        cls.op_diag = Operation.create(
            {"code": "DIAG", "name": "Diagnoză defect", "duration": 0.5, "product_id": cls.labour.id}
        )
        cls.op_fuser = Operation.create(
            {"code": "INL", "name": "Înlocuire cuptor", "duration": 1.0, "product_id": cls.labour.id}
        )
        Operation.create({"code": "CUR", "name": "Curățare și reglaje", "duration": 0.75, "product_id": cls.labour.id})
        cls.params = env["service.operating.parameter"].search([])
        env["product.pricelist"].search([("name", "ilike", "Test")]).write({"name": "Listă de prețuri standard"})

        # --- client, locație, echipament ------------------------------------------------------------
        Partner = env["res.partner"]
        cls.customer = Partner.create(
            {
                "name": "Tipografia Nord SRL",
                "is_company": True,
                "street": "Str. Ștefan cel Mare 12",
                "city": "Suceava",
                "country_id": env.ref("base.ro").id,
            }
        )
        cls.contact = Partner.create(
            {"name": "Elena Rusu", "parent_id": cls.customer.id, "phone": "0745 100 200", "type": "contact"}
        )
        cls.location = env["service.location"].create(
            {
                "name": "Sediu Suceava",
                "partner_id": cls.customer.id,
                "contact_id": cls.contact.id,
                "technician_user_id": cls.technician.id,
                "work_center_id": cls.work_center.id,
            }
        )
        model = env["service.equipment.model"].create({"name": "imageRUNNER 1643i"})
        cls.equipment = env["service.equipment"].create(
            {
                "name": "MF-0231",
                "partner_id": cls.customer.id,
                "contact_id": cls.contact.id,
                "service_location_id": cls.location.id,
                "technician_user_id": cls.technician.id,
                "work_center_id": cls.work_center.id,
                "model_id": model.id,
                "serial_no": "2KX04315",
                "localization": "Etaj 1, birou DTP",
            }
        )

        # numerele documentelor nu depind de rulările anterioare din aceeași bază
        cls._reset_sequences()

        # --- sesizarea, în stadiul „Nou” ----------------------------------------------------------
        Notification = env["service.notification"]
        cls.notification = Notification.create(
            {
                "equipment_id": cls.equipment.id,
                "service_location_id": cls.location.id,
                "partner_id": cls.customer.id,
                "contact_id": cls.contact.id,
                "address_id": cls.customer.id,
                "user_id": cls.technician.id,
                "work_center_id": cls.work_center.id,
                "priority": "3",
                "category": "defect_finding",
                "subject": "Blocaj hârtie și pete pe copii",
                "description": "Hârtia se blochează la ieșire, iar copiile au pete gri pe margine.",
                "item_ids": [
                    Command.create(
                        {"product_id": cls.fuser.id, "name": cls.fuser.name, "product_uom": cls.fuser.uom_id.id}
                    ),
                    Command.create(
                        {"product_id": cls.toner.id, "name": cls.toner.name, "product_uom": cls.toner.uom_id.id}
                    ),
                ],
                "operation_ids": [
                    Command.create({"operation_id": cls.op_diag.id, "duration": 0.5}),
                    Command.create({"operation_id": cls.op_fuser.id, "duration": 1.0}),
                ],
            }
        )
        # o a doua sesizare, deja preluată, ca lista să nu fie goală
        Notification.create(
            {
                "equipment_id": cls.equipment.id,
                "partner_id": cls.customer.id,
                "contact_id": cls.contact.id,
                "user_id": cls.technician.id,
                "work_center_id": cls.work_center.id,
                "priority": "2",
                "category": "delivery",
                "subject": "Toner pentru luna următoare",
                "item_ids": [Command.create({"product_id": cls.toner.id, "quantity": 2})],
            }
        ).with_context(no_message=True).action_assign()
        env.flush_all()

    @classmethod
    def _reset_sequences(cls, names=("sequence_notification", "sequence_order", "sequence_warranty")):
        for name in names:
            cls.env.ref(f"{MODULE}.{name}").number_next_actual = 1

    # --- pașii fluxului, executați între capturi ---------------------------------------------------

    def _start_notification(self):
        self.notification.with_context(no_message=True).action_assign()
        self.notification.action_start()

    def _create_order(self):
        action = self.notification.action_order()
        order = (
            self.env["service.order"]
            .with_context(**action["context"])
            .create({"type_id": self.order_type.id, "reason_id": self.reason.id, "address_id": self.customer.id})
        )
        order.action_acknowledge()
        return order

    def _create_quotation(self, order):
        action = order.new_sale_order_button()
        return self.env["sale.order"].with_context(**action["context"]).create({})

    def _work(self, order):
        order.action_start_on_way()
        order.action_start()
        order.parameter_ids = [Command.set(self.env.ref(f"{MODULE}.equi_work_again").ids)]
        order.description = "Cuptorul înlocuit; test de 50 de copii fără blocaje sau pete."
        action = order.new_delivery_button()
        picking = self.env["stock.picking"].with_context(**action["context"]).create({})
        picking.action_confirm()
        return picking

    def _finish(self, order):
        order.action_work_done()
        order.action_done()

    def _warranty(self):
        warranty = self.env["service.warranty"].create(
            {
                "type": "warranty",
                "equipment_id": self.equipment.id,
                "partner_id": self.customer.id,
                "user_id": self.technician.id,
                "state": "progress",
                "description": "Cilindrul livrat acum 4 luni lasă dungi; înlocuire în garanție.",
                "item_ids": [
                    Command.create(
                        {
                            "product_id": self.drum.id,
                            "name": self.drum.name,
                            "product_uom": self.drum.uom_id.id,
                            # ultimul preț cunoscut; livrarea scrie costul real
                            "price_unit": 400.0,
                        }
                    )
                ],
            }
        )
        warranty.request_approval()
        warranty.clarifications_state = "required"
        return warranty

    def _approve_and_deliver(self, warranty):
        warranty.approve()
        action = warranty.new_delivery_button()
        picking = self.env["stock.picking"].with_context(**action["context"]).create({})
        picking.action_confirm()
        picking.action_assign()
        picking.move_ids.quantity = picking.move_ids.product_uom_qty
        picking.move_ids.picked = True
        picking.with_user(self.approver).button_validate()
        return picking

    # --- capturi ----------------------------------------------------------------------------------

    def _ref(self, xmlid):
        return self.env.ref(xmlid).id

    def _url(self, record, action, menu=None):
        url = f"id={record.id}&action={self._ref(action)}&model={record._name}&view_type=form"
        if menu:
            url += f"&menu_id={self._ref(menu)}"
        return url

    def _shots_config(self):
        menu_conf = self._ref(f"{MODULE}.menu_service_config_order")
        return [
            {
                "url": self._url(
                    self.work_center, f"{MODULE}.action_service_work_center", f"{MODULE}.menu_service_work_center"
                ),
                "name": "01_centru_lucru.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='location_id']", "div[name='picking_type_id']"],
            },
            {
                "url": self._url(
                    self.order_type, f"{MODULE}.action_service_order_type", f"{MODULE}.menu_service_order_type"
                ),
                "name": "02_tip_comanda.png",
                "wait": ".o_form_view",
                "highlight": [
                    "div[name='category']",
                    "div[name='with_travel']",
                    "div[name='can_delivered']",
                    "div[name='can_ordered']",
                ],
            },
            {
                "url": f"action={self._ref(f'{MODULE}.action_service_operation')}&menu_id={menu_conf}"
                "&model=service.operation&view_type=list",
                "name": "03_operatii.png",
                "wait": ".o_list_view",
                "highlight": ["tbody tr:first-child td[name='duration']", "tbody tr:first-child td[name='product_id']"],
            },
            {
                "url": f"action={self._ref('stock.action_stock_config_settings')}&model=res.config.settings&view_type=form",
                "name": "04_setari_livrari.png",
                "wait": "#warranty_picking_type",
                "timeout": 60000,
                "eval": "document.querySelector('#service_picking_type').scrollIntoView({block: 'center'})",
                "highlight": ["#service_picking_type", "#warranty_picking_type", "#recondition_picking_type"],
            },
        ]

    def _shots_notification_new(self):
        act = f"{MODULE}.action_service_notification"
        menu = f"{MODULE}.menu_service_notification"
        return [
            {
                "url": self._url(self.notification, act, menu),
                "name": "05_sesizare_noua.png",
                "wait": ".o_form_view",
                "highlight": [
                    "div[name='equipment_id']",
                    "div[name='user_id']",
                    "button[name='action_assign']",
                    "button[name='action_taking']",
                ],
                "full": True,
            },
        ]

    def _shots_notification_progress(self):
        act = f"{MODULE}.action_service_notification"
        menu = f"{MODULE}.menu_service_notification"
        return [
            {
                "url": self._url(self.notification, act, menu),
                "name": "06_sesizare_in_lucru.png",
                "wait": ".o_form_view",
                "highlight": [
                    "button[name='action_order']",
                    "button[name='new_sale_order_button']",
                    ".o_field_one2many[name='item_ids'] tbody tr:first-child button[name='action_product_forecast_report']",
                ],
                "full": True,
            },
        ]

    def _shots_order(self, order, quotation):
        act = f"{MODULE}.action_service_order"
        menu = f"{MODULE}.menu_service_order"
        return [
            {
                "url": self._url(order, act, menu),
                "name": "07_comanda_confirmata.png",
                "wait": ".o_form_view",
                "click_tab": {"ro_RO": "Componente", "en_US": "Components"},
                "highlight": [
                    "button[name='action_start_on_way']",
                    "button[name='new_sale_order_button']",
                    "div[name='available_state']",
                ],
                "full": True,
            },
            {
                "url": f"id={quotation.id}&model=sale.order&view_type=form",
                "name": "08_oferta_client.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='partner_id']", "div[name='order_line'] table"],
                "full": True,
            },
        ]

    def _shots_work(self, order, picking):
        act = f"{MODULE}.action_service_order"
        menu = f"{MODULE}.menu_service_order"
        return [
            {
                "url": self._url(order, act, menu),
                "name": "09_comanda_in_lucru.png",
                "wait": ".o_form_view",
                "click_tab": {"ro_RO": "Parametri", "en_US": "Parameters"},
                "highlight": [
                    "button[name='action_work_done']",
                    "button[name='new_delivery_button']",
                    ".o_field_widget[name='parameter_ids']",
                ],
                "full": True,
            },
            {
                "url": f"id={picking.id}&model=stock.picking&view_type=form",
                "name": "10_livrare_piese.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='notification_id']", "div[name='origin']"],
                "full": True,
            },
        ]

    def _shots_done(self, order):
        act = f"{MODULE}.action_service_notification"
        menu = f"{MODULE}.menu_service_notification"
        return [
            self.report_shot(f"{MODULE}.report_service_order", order, "11_raport_comanda.png"),
            self.report_shot(f"{MODULE}.report_handover_report", order, "12_proces_verbal_predare.png"),
            {
                "url": self._url(self.notification, act, menu),
                "name": "13_sesizare_finalizata.png",
                "wait": ".o_form_view",
                "click_tab": {"ro_RO": "Alte informații", "en_US": "Other Info"},
                "highlight": ["div[name='order_id']", "div[name='date_done']"],
                "full": True,
            },
        ]

    def _shots_warranty(self, warranty, approved=False):
        act = f"{MODULE}.action_service_warranty"
        menu = f"{MODULE}.menu_service_warranty"
        if not approved:
            return [
                {
                    "url": self._url(warranty, act, menu),
                    "name": "14_garantie_aprobare.png",
                    "wait": ".o_form_view",
                    "highlight": ["button[name='approve']", "div[name='clarifications_state']"],
                    "full": True,
                }
            ]
        return [
            {
                "url": self._url(warranty, act, menu),
                "name": "15_garantie_livrata.png",
                "wait": ".o_form_view",
                "highlight": [
                    "div[name='picking_id']",
                    ".o_field_one2many[name='item_ids'] tbody tr:first-child td[name='price_unit']",
                    "button[name='set_done']",
                ],
                "full": True,
            }
        ]

    def _shots_equipment(self):
        return [
            {
                "url": f"id={self.equipment.id}&model=service.equipment&view_type=form",
                "name": "16_echipament_istoric_service.png",
                "wait": ".o_form_view",
                "highlight": [
                    "button[name='notification_button']",
                    "button[name='order_button']",
                    "button[name='action_equipment_open_warranty']",
                    "div[name='work_center_id']",
                ],
            }
        ]

    def _capture_flow(self, lang):
        kwargs = {"lang": lang} if lang != "ro_RO" else {}
        # rapoartele se tipăresc în limba clientului
        self.customer.lang = lang
        # comanda și garanția se creează în fiecare rulare: aceleași numere în RO și în EN
        self._reset_sequences(("sequence_order", "sequence_warranty"))
        self.out_type.sequence_id.number_next_actual = 1
        self.capture_screenshots(self._shots_config() + self._shots_notification_new(), **kwargs)
        self._start_notification()
        self.capture_screenshots(self._shots_notification_progress(), **kwargs)
        order = self._create_order()
        quotation = self._create_quotation(order)
        self.capture_screenshots(self._shots_order(order, quotation), **kwargs)
        picking = self._work(order)
        self.capture_screenshots(self._shots_work(order, picking), **kwargs)
        self._finish(order)
        self.capture_screenshots(self._shots_done(order), **kwargs)
        warranty = self._warranty()
        self.capture_screenshots(self._shots_warranty(warranty), **kwargs)
        self._approve_and_deliver(warranty)
        self.capture_screenshots(self._shots_warranty(warranty, approved=True) + self._shots_equipment(), **kwargs)

    def test_capture_fise(self):
        self._capture_flow("ro_RO")

    def test_capture_usage(self):
        self._capture_flow("en_US")

    # --- GIF demo -------------------------------------------------------------------------------

    def _gif_steps(self):
        act_not = self._ref(f"{MODULE}.action_service_notification")
        menu_not = self._ref(f"{MODULE}.menu_service_notification")
        return [
            {
                "goto": f"id={self.notification.id}&action={act_not}&menu_id={menu_not}"
                "&model=service.notification&view_type=form",
                "wait": ".o_form_view",
            },
            {
                "caption": {
                    "ro_RO": "Clientul anunță un defect la echipament",
                    "en_US": "The customer reports a fault on the equipment",
                },
                "move": "div[name='equipment_id']",
                "hold": 2500,
            },
            {
                "caption": {
                    "ro_RO": "Sesizarea se atribuie tehnicianului",
                    "en_US": "The notification is assigned to the technician",
                },
                "click": "button[name='action_assign']",
                "wait_after": "button[name='action_start']",
                "hold": 1500,
            },
            {"click": "button[name='action_start']", "wait_after": "button[name='action_order']", "hold": 1200},
            {
                "caption": {
                    "ro_RO": "Piesele și operațiile trec în comanda de service",
                    "en_US": "Parts and operations move to the service order",
                },
                "click": "button[name='action_order']",
                "wait_after": ".o_form_view div[name='type_id']",
                "hold": 1500,
            },
            {"type": self.order_type.name, "into": "type_id"},
            {"wait": ".o-autocomplete--dropdown-menu", "click": ".o-autocomplete--dropdown-item:first-child"},
            {"click": ".o_form_button_save", "wait_after": "button[name='action_acknowledge']", "hold": 1000},
            {
                "caption": {
                    "ro_RO": "Tehnicianul confirmă și pornește spre client",
                    "en_US": "The technician confirms and heads to the customer",
                },
                "click": "button[name='action_acknowledge']",
                "wait_after": "button[name='action_start_on_way']",
                "hold": 1200,
            },
            {"click": "button[name='action_start_on_way']", "wait_after": "button[name='action_start']", "hold": 1200},
            {"click": "button[name='action_start']", "wait_after": "button[name='action_work_done']", "hold": 1200},
            {
                "caption": {
                    "ro_RO": "La final, lucrarea se predă clientului",
                    "en_US": "Finally, the work is handed over to the customer",
                },
                "click": "button[name='action_work_done']",
                "wait_after": ".o_statusbar_buttons",
                "hold": 3000,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        # EN -> static/description/en/demo.gif (limba paginii de Apps)
        self.capture_gif(self._gif_steps(), lang="en_US")
