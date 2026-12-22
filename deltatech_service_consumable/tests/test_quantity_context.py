# ©  2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo.tests import tagged

from odoo.addons.deltatech_service_equipment_base.tests.test_service import TestService


@tagged("post_install", "-at_install")
class TestConsumableQuantityContext(TestService):
    def setUp(self):
        super().setUp()
        picking_type = self.env["stock.picking.type"].create(
            {"name": "Service Test Type", "code": "outgoing", "sequence_code": "STT"}
        )
        self.env["ir.config_parameter"].sudo().set_param("service.picking_type_for_service", picking_type.id)
        self.picking_type = picking_type
        self.product_ab = self.env["product.product"].create(
            {"name": "Test consumable", "type": "consu", "is_storable": True, "shelf_life": 10.0}
        )
        self.item = self.env["service.consumable.item"].create(
            {"type_id": self.equipment_type.id, "product_id": self.product_ab.id}
        )
        Equipment = self.env["service.equipment"]
        vals = {"type_id": self.equipment_type.id, "model_id": self.equipment_model.id}
        self.equip_a = Equipment.create(dict(vals, name="Equipment A"))
        self.equip_b = Equipment.create(dict(vals, name="Equipment B"))
        self._deliver(self.equip_a, 3.0)

    def _deliver(self, equipment, qty):
        picking = self.env["stock.picking"].create(
            {
                "picking_type_id": self.picking_type.id,
                "location_id": self.env.ref("stock.stock_location_stock").id,
                "location_dest_id": self.env.ref("stock.stock_location_customers").id,
                "equipment_id": equipment.id,
                "move_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product_ab.id,
                            "product_uom_qty": qty,
                            "product_uom": self.product_ab.uom_id.id,
                            "location_id": self.env.ref("stock.stock_location_stock").id,
                            "location_dest_id": self.env.ref("stock.stock_location_customers").id,
                        },
                    )
                ],
            }
        )
        picking.action_confirm()
        picking.move_ids.quantity = qty
        picking.move_ids.picked = True
        picking._action_done()
        self.assertEqual(picking.state, "done")

    def test_quantity_not_shared_between_equipment(self):
        """Same item read for two equipments in one transaction keeps separate values."""
        for first, second in ((self.equip_a, self.equip_b), (self.equip_b, self.equip_a)):
            self.env.invalidate_all()
            qty_first = self.item.with_context(equipment_id=first.id).quantity
            qty_second = self.item.with_context(equipment_id=second.id).quantity
            expected = {self.equip_a: 30.0, self.equip_b: 0.0}
            self.assertEqual(qty_first, expected[first])
            self.assertEqual(qty_second, expected[second])

    def test_equipment_id_view_not_shared(self):
        self.env.invalidate_all()
        item_a = self.item.with_context(equipment_id=self.equip_a.id)
        item_b = self.item.with_context(equipment_id=self.equip_b.id)
        self.assertEqual(item_a.equipment_id, self.equip_a)
        self.assertEqual(item_b.equipment_id, self.equip_b)
