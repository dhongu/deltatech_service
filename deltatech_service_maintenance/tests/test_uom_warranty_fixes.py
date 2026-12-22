# ©  2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo.tests import tagged

from .common import TestServiceBase


@tagged("post_install", "-at_install")
class TestServiceUomWarrantyFixes(TestServiceBase):
    def setUp(self):
        super().setUp()
        self.picking_type = self.env.ref("stock.picking_type_out")
        self.uom_dozen = self.env.ref("uom.product_uom_dozen")
        self.order_type = self.env["service.order.type"].create({"name": "Test Type"})
        self.product.is_storable = True
        self.warehouse = self.env["stock.warehouse"].search([("company_id", "=", self.env.company.id)], limit=1)

    def _stock(self, qty):
        self.env["stock.quant"]._update_available_quantity(self.product, self.warehouse.lot_stock_id, qty)

    # SERVICE-016
    def _warranty_picking(self):
        warranty = self.env["service.warranty"].create(
            {
                "type": "warranty",
                "partner_id": self.partner.id,
                "item_ids": [(0, 0, {"product_id": self.product.id, "quantity": 5.0, "price_unit": 1.0})],
            }
        )
        picking = self.env["stock.picking"].create(
            {
                "partner_id": self.partner.id,
                "picking_type_id": self.picking_type.id,
                "warranty_id": warranty.id,
                "move_ids": [
                    (
                        0,
                        0,
                        {"product_id": self.product.id, "product_uom_qty": 5.0, "product_uom": self.product.uom_id.id},
                    )
                ],
            }
        )
        return warranty, picking

    def test_backorder_keeps_warranty_without_context(self):
        self._stock(2.0)
        warranty, picking = self._warranty_picking()
        # a plain environment, as when the transfer is reopened from the Stock menu
        picking = self.env["stock.picking"].browse(picking.id)
        picking.action_confirm()
        picking.move_ids.quantity = 2.0
        picking.move_ids.picked = True
        picking._action_done()
        backorder = self.env["stock.picking"].search([("backorder_id", "=", picking.id)])
        self.assertEqual(backorder.warranty_id, warranty)

    def test_return_keeps_warranty_without_context(self):
        self._stock(5.0)
        warranty, picking = self._warranty_picking()
        picking.action_confirm()
        picking.move_ids.quantity = 5.0
        picking.move_ids.picked = True
        picking._action_done()
        wizard = self.env["stock.return.picking"].with_context(active_id=picking.id, active_model="stock.picking")
        wizard = wizard.create({"picking_id": picking.id})
        wizard.product_return_moves.quantity = 5.0
        return_picking = self.env["stock.picking"].browse(wizard._create_return().id)
        self.assertEqual(return_picking.warranty_id, warranty)

    def test_manual_copy_does_not_keep_warranty(self):
        warranty, picking = self._warranty_picking()
        self.assertFalse(picking.copy().warranty_id)

    # SERVICE-015
    def _order(self, qty, uom):
        return self.env["service.order"].create(
            {
                "partner_id": self.partner.id,
                "work_center_id": self.work_center.id,
                "type_id": self.order_type.id,
                "component_ids": [
                    (0, 0, {"product_id": self.product.id, "quantity": qty, "product_uom": uom.id}),
                ],
            }
        )

    def test_availability_converts_component_uom(self):
        self._stock(10.0)
        order = self._order(2.0, self.uom_dozen)  # 24 units
        component = order.component_ids
        self.assertTrue(component.stock_issue)
        self.assertTrue(component.stock_location_issue or component.stock_issue)
        order.invalidate_recordset(["available_state"])
        self.assertEqual(order.available_state, "partially")

    def test_availability_same_unit_baseline(self):
        self._stock(30.0)
        order = self._order(2.0, self.uom_dozen)
        self.assertFalse(order.component_ids.stock_issue)

    def test_notification_availability_converts_uom(self):
        self._stock(10.0)
        notification = self.env["service.notification"].create(
            {
                "partner_id": self.partner.id,
                "item_ids": [
                    (0, 0, {"product_id": self.product.id, "quantity": 2.0, "product_uom": self.uom_dozen.id})
                ],
            }
        )
        self.assertTrue(notification.item_ids.stock_issue)
        notification.item_ids.quantity = 0.5  # 6 units
        self.assertFalse(notification.item_ids.stock_issue)

    # SERVICE-014
    def test_notification_sale_keeps_uom(self):
        notification = self.env["service.notification"].create(
            {
                "partner_id": self.partner.id,
                "item_ids": [
                    (0, 0, {"product_id": self.product.id, "quantity": 2.0, "product_uom": self.uom_dozen.id})
                ],
            }
        )
        action = notification.new_sale_order_button()
        values = action["context"]["default_order_line"][0][2]
        self.assertEqual(values["product_uom_id"], self.uom_dozen.id)
        self.assertEqual(values["product_uom_qty"], 2.0)

    def test_order_new_sale_keeps_uom(self):
        order = self._order(2.0, self.uom_dozen)
        action = order.new_sale_order_button()
        values = action["context"]["default_order_line"][0][2]
        self.assertEqual(values["product_uom_id"], self.uom_dozen.id)

    def test_order_existing_sale_converts_uom(self):
        order = self._order(2.0, self.uom_dozen)
        sale = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "service_order_id": order.id,
                "order_line": [(0, 0, {"product_id": self.product.id, "product_uom_qty": 1.0})],
            }
        )
        order.new_sale_order_button()
        self.assertEqual(sale.order_line.product_uom_id, self.product.uom_id)
        self.assertEqual(sale.order_line.product_uom_qty, 24.0)
        # a missing line is created in the unit of the component
        order.component_ids.product_uom = self.uom_dozen
        sale.order_line.unlink()
        order.new_sale_order_button()
        self.assertEqual(sale.order_line.product_uom_id, self.uom_dozen)
        self.assertEqual(sale.order_line.product_uom_qty, 2.0)
