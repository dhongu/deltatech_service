# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.fields import Command
from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestTypeConsumables(TransactionCase):
    """CONSUMABLE-009: the existing equipment follows the consumables of its type."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        picking_type = cls.env.ref("stock.picking_type_out")
        cls.env["ir.config_parameter"].sudo().set_param("service.picking_type_for_service", picking_type.id)
        cls.product_1, cls.product_2, cls.product_3 = cls.env["product.product"].create(
            [{"name": f"Test Consumable {i}", "is_storable": True} for i in range(3)]
        )
        cls.type_a, cls.type_b = cls.env["service.equipment.type"].create(
            [{"name": "Test Type A"}, {"name": "Test Type B"}]
        )
        cls.item_1 = cls._item(cls.type_a, cls.product_1)
        cls.equipment = cls._equipment(cls.type_a)
        cls.equipment_b = cls._equipment(cls.type_b)
        cls.env.flush_all()

    @classmethod
    def _item(cls, equipment_type, product):
        return cls.env["service.consumable.item"].create({"type_id": equipment_type.id, "product_id": product.id})

    @classmethod
    def _equipment(cls, equipment_type):
        return cls.env["service.equipment"].create(
            {"name": f"Test Equipment {equipment_type.name}", "type_id": equipment_type.id}
        )

    def _items(self, equipment):
        self.env.flush_all()
        self.env.invalidate_all()
        return equipment.consumable_item_ids

    def test_added_item_reaches_existing_equipment(self):
        item = self._item(self.type_a, self.product_2)
        self.assertEqual(self._items(self.equipment), self.item_1 | item)
        self.assertEqual(self._items(self._equipment(self.type_a)), self.item_1 | item)
        self.assertFalse(self._items(self.equipment_b))

    def test_added_from_type_form(self):
        with Form(self.type_a) as type_form, type_form.consumable_item_ids.new() as line:
            line.product_id = self.product_2
        self.assertEqual(self._items(self.equipment).product_id, self.product_1 | self.product_2)

    def test_added_before_equipment_is_flushed(self):
        """The pending computation of a new equipment is not replaced by the added item."""
        equipment = self._equipment(self.type_a)
        item = self._item(self.type_a, self.product_2)
        self.assertEqual(self._items(equipment), self.item_1 | item)

    def test_deleted_item_leaves_equipment(self):
        self.item_1.unlink()
        self.assertFalse(self._items(self.equipment))

    def test_item_moved_to_other_type(self):
        self.item_1.type_id = self.type_b
        self.assertFalse(self._items(self.equipment))
        self.assertEqual(self._items(self.equipment_b), self.item_1)

    def test_manual_changes_are_kept(self):
        """Only the changed item is synchronized: manual additions and removals stay."""
        manual = self._item(self.type_b, self.product_3)
        self.equipment.consumable_item_ids = [Command.link(manual.id), Command.unlink(self.item_1.id)]
        added = self._item(self.type_a, self.product_2)
        self.assertEqual(self._items(self.equipment), manual | added)
        added.unlink()
        self.item_1.max_qty = 5.0
        self.item_1.type_id = self.type_a
        self.assertEqual(self._items(self.equipment), manual)
