# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa consultant (RO) și pentru readme/USAGE.md (EN), plus GIF-ul demo.
#
# Seed: compania „Demo Service Termice SRL” întreține pompele de căldură ale clienților, cu o revizie
# de primăvară și una de toamnă. Tipul de echipament „Pompă de căldură aer-apă” are piese, verificări
# și măsurători marcate pe tipurile de mentenanță; la Hotel Bucovina SRL sunt instalate două pompe,
# PC-01 și PC-02. Revizia de toamnă e o sarcină de proiect cu câte o subsarcină pe pompă: alegerea
# echipamentului încarcă lista de lucru, tehnicianul o bifează, iar la final se tipărește raportul.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_service_task,deltatech_doc_screenshots \
#       --test-tags=/deltatech_service_task:TestServiceTaskScreenshots --stop-after-init
import unittest

from dateutil.relativedelta import relativedelta

from odoo import Command, fields
from odoo.tests import Form, tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

MODULE = "deltatech_service_task"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestServiceTaskScreenshots(ScreenshotCase or object):
    screenshots_module = MODULE

    @classmethod
    def setUpClass(cls):
        # tooling-ul de capturi trăiește în suita deltatech și poate lipsi din CI-ul acestui repo
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.env = cls.env(su=True)
        cls.prepare_ro_company(name="Demo Service Termice SRL")
        env = cls.env
        company = env.company
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id, "tz": "Europe/Bucharest"})
        admin.partner_id.name = "Andrei Popescu"
        admin.group_ids = [
            Command.link(env.ref("deltatech_service_base.group_service_manager").id),
            Command.link(env.ref("project.group_project_manager").id),
        ]

        # --- echipa: doi tehnicieni cu utilizator și un ajutor fără utilizator ------------------
        Users = env["res.users"].with_context(no_reset_password=True)
        Employee = env["hr.employee"]
        cls.technicians = env["res.users"]
        for name, login in (("Mihai Ionescu", "mihai.ionescu.demo"), ("Radu Lungu", "radu.lungu.demo")):
            user = Users.create(
                {
                    "name": name,
                    "login": login,
                    "company_id": company.id,
                    "company_ids": [Command.set(company.ids)],
                    "group_ids": [
                        Command.link(env.ref("project.group_project_user").id),
                        Command.link(env.ref("deltatech_service_base.group_service_user").id),
                    ],
                }
            )
            cls.technicians |= user
            if not Employee.search([("user_id", "=", user.id)]):
                Employee.create({"name": name, "user_id": user.id, "company_id": company.id})
        cls.helper = Employee.create({"name": "Sorin Pavel", "company_id": company.id})

        # --- tipurile de mentenanță și șablonul tipului de echipament -----------------------------
        MType = env["service.maintenance.type"]
        cls.spring = MType.create({"name": "Revizie de primăvară", "sequence": 10, "color": 10})
        cls.autumn = MType.create({"name": "Revizie de toamnă", "sequence": 20, "color": 2})
        MType.create({"name": "Intervenție intermediară", "sequence": 30, "color": 4})

        unit = env.ref("uom.product_uom_unit")
        Uom = env["uom.uom"]
        uom_bar = Uom.create({"name": "bar", "relative_factor": 1.0, "relative_uom_id": unit.id})
        uom_deg = Uom.create({"name": "°C", "relative_factor": 1.0, "relative_uom_id": unit.id})

        Part = env["service.part"]
        Check = env["service.check"]
        Meas = env["service.measurement"]
        both = []
        spring = [Command.set(cls.spring.ids)]
        autumn = [Command.set(cls.autumn.ids)]
        parts = [
            (Part.create({"name": "Filtru de apă Y"}), both),
            (Part.create({"name": "Garnituri racorduri"}), spring),
            (Part.create({"name": "Anod de magneziu boiler"}), autumn),
        ]
        checks = [
            (Check.create({"name": "Presiune circuit hidraulic"}), both),
            (Check.create({"name": "Curățare evaporator și lamele"}), spring),
            (Check.create({"name": "Concentrație antigel"}), autumn),
            (Check.create({"name": "Strângere borne electrice"}), both),
        ]
        measurements = [
            (Meas.create({"name": "Presiune circuit", "uom_id": uom_bar.id}), both),
            (Meas.create({"name": "Temperatură tur", "uom_id": uom_deg.id}), both),
            (Meas.create({"name": "Temperatură retur", "uom_id": uom_deg.id}), autumn),
        ]
        category = env["service.equipment.category"].create({"name": "Echipamente termice"})
        cls.eq_type = env["service.equipment.type"].create(
            {
                "name": "Pompă de căldură aer-apă",
                "category_id": category.id,
                "part_template_ids": [
                    Command.create({"part_id": p.id, "sequence": (i + 1) * 10, "maintenance_type_ids": mt})
                    for i, (p, mt) in enumerate(parts)
                ],
                "check_template_ids": [
                    Command.create({"check_id": c.id, "sequence": (i + 1) * 10, "maintenance_type_ids": mt})
                    for i, (c, mt) in enumerate(checks)
                ],
                "measurement_template_ids": [
                    Command.create({"measurement_id": m.id, "sequence": (i + 1) * 10, "maintenance_type_ids": mt})
                    for i, (m, mt) in enumerate(measurements)
                ],
            }
        )

        # --- client, locație, echipamente --------------------------------------------------------
        Partner = env["res.partner"]
        cls.customer = Partner.create(
            {"name": "Hotel Bucovina SRL", "vat": "RO27496152", "city": "Suceava", "country_id": env.ref("base.ro").id}
        )
        cls.location = env["service.location"].create(
            {"name": "Hotel Bucovina - centrala termică", "partner_id": cls.customer.id}
        )
        model = env["service.equipment.model"].create({"name": "Aquarea 12 kW"})
        cls.equipments = env["service.equipment"]
        for name, serial in (("PC-01", "AQ12-50871"), ("PC-02", "AQ12-50872")):
            equipment = env["service.equipment"].create(
                {
                    "name": name,
                    "partner_id": cls.customer.id,
                    "service_location_id": cls.location.id,
                    "type_id": cls.eq_type.id,
                    "model_id": model.id,
                    "serial_no": serial,
                }
            )
            equipment.action_update_from_template()
            cls.equipments |= equipment

        # --- proiectul și revizia de toamnă ------------------------------------------------------
        cls.project = env["project.project"].create({"name": "Mentenanță pompe de căldură", "company_id": company.id})
        # Odoo 20 creează etapele implicite în limba celui care face proiectul (aici engleza);
        # un utilizator român le-ar avea în română, cu termenii din traducerea standard
        stages_ro = {"New": "Nou(ă)", "In Progress": "În desfășurare", "Done": "Efectuat", "Cancelled": "Anulat"}
        for stage in cls.project.type_ids:
            if stage.name in stages_ro:
                stage.update_field_translations("name", {"ro_RO": stages_ro[stage.name]})
        cls.parent_task = cls._task_form(
            "Revizie de toamnă - Hotel Bucovina", location=cls.location, maintenance_type=cls.autumn
        )
        cls.parent_task.employee_ids = [Command.link(cls.helper.id)]
        # subsarcinile se adaugă din tabul Subsarcini al lucrării (preiau tipul de mentenanță),
        # apoi pe fiecare se alege echipamentul, care încarcă lista de lucru
        cls.parent_task.child_ids = [
            Command.create({"name": f"Revizie {equipment.name}", "project_id": cls.project.id})
            for equipment in cls.equipments
        ]
        cls.sub_tasks = cls.parent_task.child_ids.sorted("name")
        deadline = fields.Date.today() + relativedelta(days=7)
        (cls.parent_task | cls.sub_tasks).date_deadline = deadline
        for task, equipment in zip(cls.sub_tasks, cls.equipments, strict=True):
            with Form(task) as form:
                form.service_equipment_id = equipment
                for user in cls.technicians:
                    form.user_ids.add(user)
        # o revizie de primăvară închisă, ca istoricul echipamentului să aibă două intervenții
        cls.spring_task = cls._task_form(
            "Revizie de primăvară PC-01", equipment=cls.equipments[0], maintenance_type=cls.spring
        )
        cls._fill(cls.spring_task, ok=True)
        env.flush_all()

    @classmethod
    def _task_form(cls, name, equipment=None, location=None, maintenance_type=None):
        with Form(cls.env["project.task"].with_context(default_project_id=cls.project.id)) as form:
            form.name = name
            if maintenance_type:
                form.maintenance_type_id = maintenance_type
            if location:
                form.service_location_id = location
            if equipment:
                form.service_equipment_id = equipment
            for user in cls.technicians:
                form.user_ids.add(user)
        return form.record

    @classmethod
    def _fill(cls, task, ok=False, values=None):
        """Lista de lucru completată de tehnician: bife, valori și o observație."""
        for line in task.part_ids:
            line.is_ok = True
        for line in task.check_ids:
            if not ok and "antigel" in line.check_id.name:
                line.note = "Concentrație 28 %: s-a completat cu 2 l de antigel."
            else:
                line.is_ok = True
        values = values or {"Presiune circuit": 1.8, "Temperatură tur": 45.0, "Temperatură retur": 39.5}
        for line in task.measurement_ids:
            if values.get(line.measurement_id.name) is None:
                # măsurătoarea nu s-a putut face: apare N/A în raport
                line.is_not_applicable = True
            else:
                line.value = values[line.measurement_id.name]

    # --- capturi ----------------------------------------------------------------------------------

    def _ref(self, xmlid):
        return self.env.ref(xmlid).id

    def _task_url(self, task):
        return (
            f"id={task.id}&action={self._ref('project.action_view_all_task')}"
            f"&menu_id={self._ref('project.menu_main_pm')}&model=project.task&view_type=form"
        )

    def _shots_config(self):
        return [
            {
                "url": f"action={self._ref(f'{MODULE}.action_service_maintenance_type')}"
                f"&menu_id={self._ref(f'{MODULE}.menu_service_maintenance_type')}"
                "&model=service.maintenance.type&view_type=list",
                "name": "01_tipuri_mentenanta.png",
                "wait": ".o_list_view",
            },
            {
                "url": f"id={self.eq_type.id}&model=service.equipment.type&view_type=form",
                "name": "02_sablon_tip_echipament.png",
                "wait": ".o_form_view",
                "click_tab": {"ro_RO": "Verificări", "en_US": "Checks"},
                "highlight": [".o_field_one2many[name='check_template_ids'] th[data-name='maintenance_type_ids']"],
                "full": True,
            },
        ]

    def _shots_task(self, sub_task):
        return [
            {
                "url": self._task_url(self.parent_task),
                "name": "03_lucrare_parinte.png",
                "wait": ".o_form_view",
                "eval": "document.querySelector(\".nav-link[name='sub_tasks_page']\").click()",
                "highlight": [
                    "div[name='service_location_id']",
                    "div[name='maintenance_type_id']",
                    "div[name='employee_ids']",
                    ".nav-link[name='sub_tasks_page']",
                ],
            },
            {
                "url": self._task_url(sub_task),
                "name": "04_subsarcina_piese.png",
                "wait": ".o_form_view",
                "eval": "document.querySelector(\".nav-link[name='parts']\").click()",
                "highlight": ["div[name='service_equipment_id']", "div[name='maintenance_type_id']"],
                "full": True,
            },
        ]

    def _shots_filled(self, sub_task):
        return [
            {
                "url": self._task_url(sub_task),
                "name": "05_subsarcina_verificari.png",
                "wait": ".o_form_view",
                "eval": "document.querySelector(\".nav-link[name='checks']\").click()",
                "highlight": [
                    ".o_field_one2many[name='check_ids'] tbody tr:first-child td[name='is_ok']",
                    ".o_field_one2many[name='check_ids'] tbody tr:nth-child(2) td[name='note']",
                ],
                "full": True,
            },
            {
                "url": self._task_url(sub_task),
                "name": "06_subsarcina_masuratori.png",
                "wait": ".o_form_view",
                "eval": "document.querySelector(\".nav-link[name='measurements']\").click()",
                "highlight": [".o_field_one2many[name='measurement_ids'] tbody tr:first-child td[name='value']"],
                "full": True,
            },
            self.report_shot(
                f"{MODULE}.report_project_task_service_template", self.parent_task, "07_raport_service.png"
            ),
            {
                "url": f"id={self.equipments[0].id}&model=service.equipment&view_type=form",
                "name": "08_echipament_istoric.png",
                "wait": ".o_form_view",
                "highlight": [
                    "button[name='action_view_task_history']",
                    "button[name='action_view_part_history']",
                    "button[name='action_view_check_history']",
                    "button[name='action_view_measurement_history']",
                ],
            },
            {
                "url": f"id={self.equipments[0].id}&model=service.equipment&view_type=form",
                "name": "09_istoric_verificari.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='action_view_check_history']",
                "wait_after": ".o_list_view",
            },
        ]

    def _capture_flow(self, lang):
        kwargs = {"lang": lang} if lang != "ro_RO" else {}
        sub_task = self.sub_tasks[0]
        self.capture_screenshots(self._shots_config() + self._shots_task(sub_task), **kwargs)
        self._fill(self.sub_tasks[0])
        self._fill(self.sub_tasks[1], values={"Presiune circuit": 1.6, "Temperatură tur": 44.0})
        self.capture_screenshots(self._shots_filled(sub_task), **kwargs)

    def test_capture_fise(self):
        self._capture_flow("ro_RO")

    def test_capture_usage(self):
        self._capture_flow("en_US")

    # --- GIF demo -------------------------------------------------------------------------------

    def _gif_steps(self):
        sub_task = self.sub_tasks[1]
        # pornim de la subsarcină fără echipament, ca alegerea lui să încarce lista de lucru
        sub_task.write(
            {
                "service_equipment_id": False,
                "part_ids": [Command.clear()],
                "check_ids": [Command.clear()],
                "measurement_ids": [Command.clear()],
            }
        )
        return [
            {"goto": self._task_url(sub_task), "wait": ".o_form_view"},
            {
                "caption": {
                    "ro_RO": "Revizia de toamnă are câte o sarcină pe echipament",
                    "en_US": "The autumn service has one task per equipment",
                },
                "move": "div[name='maintenance_type_id']",
                "hold": 2500,
            },
            {
                "caption": {
                    "ro_RO": "Alegerea echipamentului încarcă lista de lucru",
                    "en_US": "Choosing the equipment loads the checklist",
                },
                "type": "PC-02",
                "into": "service_equipment_id",
            },
            {
                "wait": ".o-autocomplete--dropdown-menu",
                "click": ".o-autocomplete--dropdown-item:first-child",
                "hold": 1500,
            },
            {"click": ".nav-link[name='checks']", "hold": 2000},
            {
                "caption": {
                    "ro_RO": "Tehnicianul bifează verificările conforme",
                    "en_US": "The technician ticks the checks that pass",
                },
                # click pe celula bifei: rândul intră în editare și bifa se comută
                "click": ".o_field_one2many[name='check_ids'] tbody tr:first-child td[name='is_ok']",
                "hold": 1000,
            },
            {"click": ".o_field_one2many[name='check_ids'] tbody tr:nth-child(3) td[name='is_ok']", "hold": 1200},
            {"click": ".nav-link[name='measurements']", "hold": 1500},
            {
                "caption": {
                    "ro_RO": "Valorile măsurate intră în raportul de service",
                    "en_US": "Measured values go into the service report",
                },
                "click": ".o_field_one2many[name='measurement_ids'] tbody tr:first-child td[name='value']",
                "hold": 500,
            },
            {
                "type": "1.8",
                "into": ".o_field_one2many[name='measurement_ids'] tbody tr:first-child td[name='value'] input",
                "clear": True,
            },
            {"click": ".o_form_button_save", "hold": 3000},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        # EN -> static/description/en/demo.gif (limba paginii de Apps)
        self.capture_gif(self._gif_steps(), lang="en_US")
