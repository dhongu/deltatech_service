# © 2026 Deltatech / Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import Form

from odoo.addons.deltatech_service_agreement.tests.test_agreement import TestAgreement
from odoo.addons.deltatech_service_equipment_base.tests.test_service import TestService


class TestMetersAndUninstall(TestAgreement, TestService):
    def _equipment(self, name, categs):
        currency = self.env.company.currency_id
        category = self.env["service.equipment.category"].create(
            {
                "name": f"Category {name}",
                "template_meter_ids": [
                    (0, 0, {"meter_categ_id": categ.id, "currency_id": currency.id}) for categ in categs
                ],
            }
        )
        eq_type = self.env["service.equipment.type"].create({"name": f"Type {name}", "category_id": category.id})
        return self.env["service.equipment"].create(
            {"name": name, "type_id": eq_type.id, "model_id": self.equipment_model.id}
        )

    def test_create_meters_batch_per_equipment(self):
        """EQUIPMENT-003: each equipment gets only the categories of its own type."""
        categ_2 = self.env["service.meter.category"].create(
            {"name": "Categ 2", "uom_id": self.env.ref("uom.product_uom_unit").id}
        )
        eq1 = self._equipment("EQ1", self.meter_category)
        eq2 = self._equipment("EQ2", categ_2)
        (eq1 | eq2).create_meters_button()
        self.assertEqual(eq1.meter_ids.meter_categ_id, self.meter_category)
        self.assertEqual(eq2.meter_ids.meter_categ_id, categ_2)

    def test_create_meters_repeat_call_no_duplicates(self):
        eq = self._equipment("EQ3", self.meter_category)
        eq.create_meters_button()
        eq.create_meters_button()
        self.assertEqual(len(eq.meter_ids), 1)

    def test_create_meters_single_record(self):
        eq = self._equipment("EQ4", self.meter_category)
        eq.create_meters_button()
        self.assertEqual(len(eq.meter_ids), 1)
        self.assertEqual(eq.meter_ids.uom_id, self.meter_category.uom_id)

    def test_can_remove_blocks_without_billed_reading(self):
        """EQUIPMENT-232: the check uses the equipment's agreement lines, not the hidden agreement_id."""
        eq = self.env["service.equipment"].create(
            {"name": "EQ-Rem", "type_id": self.equipment_type.id, "model_id": self.equipment_model.id}
        )
        meter = self.env["service.meter"].create(
            {
                "name": "MT-Rem",
                "meter_categ_id": self.meter_category.id,
                "equipment_id": eq.id,
                "uom_id": self.env.ref("uom.product_uom_unit").id,
            }
        )
        wiz_ctx = self.env["service.equi.operation"].with_context(
            active_id=eq.id, active_ids=[eq.id], default_state="rem"
        )
        # fara linii de contract cu contor: se poate elimina
        wiz = wiz_ctx.create({"service_period_id": self.date_range.id})
        wiz._compute_can_remove()
        self.assertTrue(wiz.can_remove)

        agreement = Form(self.env["service.agreement"])
        agreement.partner_id = self.partner_1
        agreement.type_id = self.agreement_type
        agreement.cycle_id = self.cycle
        with agreement.agreement_line.new() as line:
            line.product_id = self.product_ab
            line.quantity = 1
            line.price_unit = 100
            line.equipment_id = eq
            line.meter_id = meter
        agreement.save()
        self.env["service.meter.reading"].create({"meter_id": meter.id, "equipment_id": eq.id, "counter_value": 5})

        wiz = wiz_ctx.create({"service_period_id": self.date_range.id})
        self.assertFalse(wiz.agreement_id)
        wiz._compute_can_remove()
        self.assertFalse(wiz.can_remove, "Last reading has no consumption: removal must be blocked")
