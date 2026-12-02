# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.tests import Form
from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestMaintenanceTypeParent(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        MType = cls.env["service.maintenance.type"]
        cls.spring = MType.create({"name": "Spring"})
        cls.autumn = MType.create({"name": "Autumn"})
        cls.check_all = cls.env["service.check"].create({"name": "Pressure"})
        cls.check_spring = cls.env["service.check"].create({"name": "Clean evaporator"})
        cls.measurement = cls.env["service.measurement"].create({"name": "Flow temperature"})
        eq_type = cls.env["service.equipment.type"].create(
            {
                "name": "Heat pump",
                "check_template_ids": [
                    Command.create({"check_id": cls.check_all.id}),
                    Command.create(
                        {"check_id": cls.check_spring.id, "maintenance_type_ids": [Command.set(cls.spring.ids)]}
                    ),
                ],
                "measurement_template_ids": [Command.create({"measurement_id": cls.measurement.id})],
            }
        )
        cls.equipment = cls.env["service.equipment"].create({"name": "HP-01", "type_id": eq_type.id})
        cls.equipment.action_update_from_template()
        cls.project = cls.env["project.project"].create({"name": "Maintenance"})

    def test_new_subtask_takes_parent_type_before_save(self):
        parent = self.env["project.task"].create(
            {"name": "Autumn service", "project_id": self.project.id, "maintenance_type_id": self.autumn.id}
        )
        form = Form(
            self.env["project.task"].with_context(default_project_id=self.project.id, default_parent_id=parent.id)
        )
        self.assertEqual(form.maintenance_type_id, self.autumn)
        form.name = "HP-01"
        form.service_equipment_id = self.equipment
        task = form.save()
        # the spring-only check is not loaded on an autumn task
        self.assertEqual(task.check_ids.check_id, self.check_all)

    def test_note_kept_when_type_changes(self):
        form = Form(self.env["project.task"].with_context(default_project_id=self.project.id))
        form.name = "HP-01"
        form.service_equipment_id = self.equipment
        with form.measurement_ids.edit(0) as line:
            line.note = "Pressure checked by the technician"
        form.maintenance_type_id = self.spring
        task = form.save()
        self.assertEqual(task.measurement_ids.note, "Pressure checked by the technician")
        # the list was not rebuilt: the spring check was not added either
        self.assertEqual(task.check_ids.check_id, self.check_all | self.check_spring)

    def test_untouched_list_follows_type(self):
        form = Form(self.env["project.task"].with_context(default_project_id=self.project.id))
        form.name = "HP-01"
        form.service_equipment_id = self.equipment
        form.maintenance_type_id = self.autumn
        task = form.save()
        self.assertEqual(task.check_ids.check_id, self.check_all)
