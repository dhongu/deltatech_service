# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import tagged

from odoo.addons.deltatech_service_equipment_base.tests.test_service import TestService


@tagged("post_install", "-at_install")
class TestConsumableQuantityUom(TestService):
    """CONSUMABLE-006: the usage stock is computed from the delivered quantity,
    converted to the unit of measure of the product."""

    def setUp(self):
        super().setUp()
        self.picking_type = self.env["stock.picking.type"].create(
            {"name": "Service Uom Type", "code": "outgoing", "sequence_code": "SUT"}
        )
        self.env["ir.config_parameter"].sudo().set_param("service.picking_type_for_service", self.picking_type.id)
        self.stock_location = self.env.ref("stock.stock_location_stock")
        self.customer_location = self.env.ref("stock.stock_location_customers")
        self.uom_unit = self.env.ref("uom.product_uom_unit")
        self.uom_dozen = self.env.ref("uom.product_uom_dozen")
        self.product = self.env["product.product"].create(
            {
                "name": "Test toner",
                "type": "consu",
                "is_storable": True,
                "uom_id": self.uom_unit.id,
                "shelf_life": 1000.0,
            }
        )
        self.item = self.env["service.consumable.item"].create(
            {"type_id": self.equipment_type.id, "product_id": self.product.id, "max_qty": 0.0}
        )
        self.equipment = self.env["service.equipment"].create(
            {"name": "Equipment Uom", "type_id": self.equipment_type.id, "model_id": self.equipment_model.id}
        )

    def _picking(self, qty, uom):
        picking = self.env["stock.picking"].create(
            {
                "picking_type_id": self.picking_type.id,
                "location_id": self.stock_location.id,
                "location_dest_id": self.customer_location.id,
                "equipment_id": self.equipment.id,
                "move_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_uom_qty": qty,
                            "product_uom": uom.id,
                            "location_id": self.stock_location.id,
                            "location_dest_id": self.customer_location.id,
                        },
                    )
                ],
            }
        )
        picking.action_confirm()
        return picking

    def _validate(self, picking, qty, **context):
        picking.move_ids.quantity = qty
        picking.move_ids.picked = True
        picking.with_context(**context)._action_done()
        self.assertEqual(picking.state, "done")
        return picking

    def _quantity(self):
        self.env.invalidate_all()
        return self.item.with_context(equipment_id=self.equipment.id).quantity

    def _return(self, picking, qty):
        wizard = (
            self.env["stock.return.picking"]
            .with_context(active_id=picking.id, active_ids=picking.ids, active_model="stock.picking")
            .create({})
        )
        wizard.product_return_moves.quantity = qty
        action = wizard.action_create_returns()
        return_picking = self.env["stock.picking"].browse(action["res_id"])
        return self._validate(return_picking, qty)

    def test_delivery_in_product_uom(self):
        self._validate(self._picking(12.0, self.uom_unit), 12.0)
        self.assertAlmostEqual(self._quantity(), 12000.0)

    def test_delivery_in_dozen(self):
        self._validate(self._picking(1.0, self.uom_dozen), 1.0)
        self.assertAlmostEqual(self._quantity(), 12000.0)

    def test_partial_delivery_with_backorder(self):
        picking = self._validate(self._picking(2.0, self.uom_dozen), 0.5)
        self.assertTrue(picking.backorder_ids)
        self.assertAlmostEqual(self._quantity(), 6000.0)

    def test_partial_delivery_without_backorder(self):
        """The demand stays on the done move, only the delivered quantity counts."""
        picking = self._validate(self._picking(2.0, self.uom_dozen), 0.5, cancel_backorder=True)
        self.assertFalse(picking.backorder_ids)
        self.assertEqual(picking.move_ids.product_uom_qty, 2.0)
        self.assertAlmostEqual(self._quantity(), 6000.0)

    def test_cancelled_move_of_done_transfer(self):
        picking = self._picking(1.0, self.uom_unit)
        cancelled = picking.move_ids.copy({"picking_id": picking.id, "product_uom_qty": 5.0})
        cancelled._action_cancel()
        picking.move_ids.filtered(lambda m: m != cancelled).write({"quantity": 1.0, "picked": True})
        picking._action_done()
        self.assertEqual(picking.state, "done")
        self.assertEqual(cancelled.state, "cancel")
        self.assertAlmostEqual(self._quantity(), 1000.0)

    def test_over_delivery(self):
        self._validate(self._picking(1.0, self.uom_unit), 3.0)
        self.assertAlmostEqual(self._quantity(), 3000.0)

    def test_return_in_dozen(self):
        picking = self._validate(self._picking(2.0, self.uom_dozen), 2.0)
        return_picking = self._return(picking, 1.0)
        self.assertEqual(return_picking.move_ids.product_uom, self.uom_dozen)
        self.assertAlmostEqual(self._quantity(), 12000.0)

    def test_check_consumable_in_dozen(self):
        """The maximum quantity check converts the demand to the product uom."""
        picking = self._picking(1.0, self.uom_dozen)
        self.equipment.invalidate_recordset()
        message = picking.check_consumable()
        self.assertIn("(12000.0)", message)
