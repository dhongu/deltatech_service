# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestConsumableReturns(TransactionCase):
    """CONSUMABLE-007: a return made with the return wizard gets the return operation type,
    not the service one, and must still be subtracted from quantities and costs."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.stock_location = cls.env.ref("stock.stock_location_stock")
        cls.customer_location = cls.env.ref("stock.stock_location_customers")
        cls.return_type = cls.env["stock.picking.type"].create(
            {"name": "Test Service Return", "code": "incoming", "sequence_code": "TSR"}
        )
        cls.service_type = cls.env["stock.picking.type"].create(
            {
                "name": "Test Service Delivery",
                "code": "outgoing",
                "sequence_code": "TSD",
                "return_picking_type_id": cls.return_type.id,
            }
        )
        cls.env["ir.config_parameter"].sudo().set_param("service.picking_type_for_service", cls.service_type.id)
        cls.partner = cls.env["res.partner"].create({"name": "Test Return Partner"})
        cls.product = cls.env["product.product"].create(
            {"name": "Test Return Toner", "is_storable": True, "standard_price": 10.0, "shelf_life": 100.0}
        )
        cls.env["stock.quant"]._update_available_quantity(cls.product, cls.stock_location, 100.0)
        cycle = cls.env["service.cycle"].create({"name": "Test Cycle", "value": 1, "unit": "month"})
        cls.agreement = cls.env["service.agreement"].create(
            {"name": "Test Agreement Returns", "partner_id": cls.partner.id, "cycle_id": cycle.id}
        )
        equipment_type = cls.env["service.equipment.type"].create({"name": "Test Return Type"})
        cls.item = cls.env["service.consumable.item"].create(
            {"type_id": equipment_type.id, "product_id": cls.product.id}
        )
        cls.equipment = cls.env["service.equipment"].create(
            {"name": "Test Equipment Returns", "agreement_id": cls.agreement.id, "type_id": equipment_type.id}
        )

    def _validate(self, picking, quantity):
        picking.action_confirm()
        picking.action_assign()
        picking.move_ids.quantity = quantity
        picking.move_ids.picked = True
        self.assertIs(picking.button_validate(), True)
        self.assertEqual(picking.state, "done")
        return picking

    def _delivery(self, quantity, partner=None, picking_type=None):
        picking = self.env["stock.picking"].create(
            {
                "picking_type_id": (picking_type or self.service_type).id,
                "partner_id": (partner or self.partner).id,
                "location_id": self.stock_location.id,
                "location_dest_id": self.customer_location.id,
                "agreement_id": self.agreement.id,
                "equipment_id": self.equipment.id,
                "move_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_uom_qty": quantity,
                            "location_id": self.stock_location.id,
                            "location_dest_id": self.customer_location.id,
                        },
                    )
                ],
            }
        )
        return self._validate(picking, quantity)

    def _return(self, picking, quantity):
        wizard = Form(
            self.env["stock.return.picking"].with_context(active_id=picking.id, active_model="stock.picking")
        ).save()
        wizard.product_return_moves.quantity = quantity
        action = wizard.action_create_returns()
        return self._validate(self.env["stock.picking"].browse(action["res_id"]), quantity)

    def _quantity(self):
        self.env.invalidate_all()
        return self.item.with_context(equipment_id=self.equipment.id).quantity

    def _assert_delivered(self, units):
        """``units`` is the net number of consumables left at the customer."""
        self.assertEqual(self._quantity(), units * 100.0)
        self.assertEqual(self.agreement.total_costs, units * -10.0)
        self.assertEqual(self.equipment.total_costs, units * -10.0)
        self.agreement.total_costs = 0.0
        self.agreement.compute_costs()
        self.assertEqual(self.agreement.total_costs, units * -10.0)

    def test_return_is_subtracted(self):
        delivery = self._delivery(3.0)
        returned = self._return(delivery, 1.0)
        self.assertEqual(returned.picking_type_id, self.return_type)
        self.assertEqual(returned.equipment_id, self.equipment)
        self._assert_delivered(2.0)

    def test_return_of_return_is_added_back(self):
        returned = self._return(self._delivery(3.0), 2.0)
        self._return(returned, 1.0)
        self._assert_delivered(2.0)

    def test_delivered_button_lists_return_moves(self):
        delivery = self._delivery(3.0)
        returned = self._return(delivery, 1.0)
        action = self.equipment.delivered_button()
        moves = self.env["stock.move"].search(action["domain"])
        self.assertEqual(moves, delivery.move_ids | returned.move_ids)

    def test_unrelated_receipt_is_ignored(self):
        """A receipt of the return type that returns no service delivery is not counted."""
        self._delivery(3.0)
        receipt = self.env["stock.picking"].create(
            {
                "picking_type_id": self.return_type.id,
                "location_id": self.customer_location.id,
                "location_dest_id": self.stock_location.id,
                "equipment_id": self.equipment.id,
                "move_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_uom_qty": 1.0,
                            "location_id": self.customer_location.id,
                            "location_dest_id": self.stock_location.id,
                        },
                    )
                ],
            }
        )
        self._validate(receipt, 1.0)
        self.assertEqual(self._quantity(), 300.0)

    def test_full_return_then_repeated_recompute(self):
        self._return(self._delivery(3.0), 3.0)
        self.assertEqual(self.agreement.total_costs, 0.0)
        for _i in range(2):
            self.agreement.compute_costs()
            self.assertEqual(self.agreement.total_costs, 0.0)

    def test_partial_return_then_repeated_recompute(self):
        self._return(self._delivery(3.0), 1.0)
        self.assertEqual(self.agreement.total_costs, -20.0)
        for _i in range(2):
            self.agreement.compute_costs()
            self.assertEqual(self.agreement.total_costs, -20.0)

    def test_recompute_keeps_delivery_to_other_address(self):
        """The delivery goes to the address of the equipment, which may be any partner."""
        address = self.env["res.partner"].create({"name": "Test Equipment Site"})
        delivery = self._delivery(3.0, partner=address)
        self.assertEqual(self.agreement.total_costs, -30.0)
        self.agreement.compute_costs()
        self.assertEqual(self.agreement.total_costs, -30.0)
        self._return(delivery, 1.0)
        self.assertEqual(self.agreement.total_costs, -20.0)
        self.agreement.compute_costs()
        self.assertEqual(self.agreement.total_costs, -20.0)

    def test_other_operation_type_is_not_a_service_cost(self):
        """Same scope on validation as on recompute: only service deliveries and their returns."""
        other_type = self.service_type.copy({"name": "Test Invoiced Delivery", "sequence_code": "TID"})
        self._delivery(1.0)
        self._return(self._delivery(3.0, picking_type=other_type), 1.0)
        self.assertEqual(self.agreement.total_costs, -10.0)
        self.agreement.compute_costs()
        self.assertEqual(self.agreement.total_costs, -10.0)
