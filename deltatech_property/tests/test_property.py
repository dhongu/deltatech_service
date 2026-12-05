# ©  2023 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo.tests import Form
from odoo.tests.common import TransactionCase


class TestProperty(TransactionCase):
    def test_property_land(self):
        form_land = Form(self.env["property.land"])
        form_land.name = "Test"
        form_land.save()

    def test_property_building(self):
        form_building = Form(self.env["property.building"])
        form_building.name = "Test"
        form_building.save()

    def test_property_room(self):
        building = self.env["property.building"].create({"name": "Test"})
        form_room = Form(self.env["property.room"])
        form_room.building_id = building
        form_room.save()

    def test_total_price_follows_price_and_surface(self):
        land = self.env["property.land"].create({"name": "Test", "price": 10, "surface": 5})
        self.assertEqual(land.total_price, 50)
        land.price = 20
        self.assertEqual(land.total_price, 100)
        land.surface = 2
        self.assertEqual(land.total_price, 40)

    def test_default_country_keeps_context_value(self):
        company_country = self.env.company.partner_id.country_id
        land = self.env["property.land"].create({"name": "Test"})
        self.assertEqual(land.country_id, company_country)
        other = self.env["res.country"].search([("id", "!=", company_country.id)], limit=1)
        land = self.env["property.land"].with_context(default_country_id=other.id).create({"name": "Test"})
        self.assertEqual(land.country_id, other)
