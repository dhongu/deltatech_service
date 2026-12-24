# ©  2023 Deltatech
# See README.rst file on addons root folder for license details


from psycopg2 import IntegrityError

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import Form
from odoo.tests.common import TransactionCase
from odoo.tools import mute_logger


class TestServiceBase(TransactionCase):
    def test_create_cycle(self):
        cycle = Form(self.env["service.cycle"])
        cycle.name = "Test Cycle"
        cycle.value = 1
        cycle.unit = "day"
        cycle = cycle.save()
        cycle.get_cycle()

    def test_create_data_range(self):
        data_range = Form(self.env["service.date.range"])
        data_range.name = "Test Data Range"
        data_range.date_start = "2020-01-01"
        data_range.date_end = "2020-01-31"
        data_range.save()

    def test_generate_date_range(self):
        self.env["service.date.range"].generate_date_range()

    def test_get_cycle_units(self):
        """SERVICEBASE-001: get_cycle works on the record."""
        cycle = self.env["service.cycle"].create({"name": "Monthly", "value": 2, "unit": "month"})
        self.assertEqual(fields.Date.to_date("2026-01-31") + cycle.get_cycle(), fields.Date.to_date("2026-03-31"))

    def test_generate_date_range_keeps_archived(self):
        """SERVICEBASE-001: an archived monthly range is not created again."""
        ranges = self.env["service.date.range"]
        ranges.generate_date_range()
        name = fields.Date.today().replace(month=1, day=1).strftime("%Y/%m")
        first = ranges.search([("name", "=", name)])
        self.assertEqual(len(first), 1)
        first.active = False
        ranges.generate_date_range()
        self.assertFalse(ranges.search([("name", "=", name)]))
        self.assertEqual(ranges.with_context(active_test=False).search_count([("name", "=", name)]), 1)

    def test_cycle_unit_required(self):
        """SERVICECYCLE-001: a cycle cannot be saved without a unit."""
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError), self.cr.savepoint():
            self.env["service.cycle"].create({"name": "No unit", "value": 1})

    def test_get_cycle_without_unit(self):
        """SERVICECYCLE-001: an incomplete old cycle gives a message, not a TypeError."""
        cycle = self.env["service.cycle"].new({"name": "Old cycle", "value": 1})
        with self.assertRaisesRegex(UserError, "Old cycle"):
            cycle.get_cycle()
