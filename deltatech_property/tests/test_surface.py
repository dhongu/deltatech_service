# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestBuildingSurface(TransactionCase):
    """PROPERTY-001: the building area fields are computed by existing methods."""

    def test_surface_by_room_usage(self):
        building = self.env["property.building"].create(
            {
                "name": "Test Building",
                "room_ids": [
                    Command.create({"name": "1", "usage": "office", "surface": 20.0}),
                    Command.create({"name": "2", "usage": "office", "surface": 15.0}),
                    Command.create({"name": "3", "usage": "kitchen", "surface": 8.0}),
                    Command.create({"name": "4", "usage": "balcony", "surface": 4.0}),
                ],
            }
        )
        self.assertRecordValues(
            building,
            [{"surface_office": 35.0, "surface_kitchen": 8.0, "surface_bedroom": 0.0, "surface_garage": 0.0}],
        )
        building.room_ids.filtered(lambda r: r.name == "3").write({"usage": "garage", "surface": 10.0})
        self.assertRecordValues(building, [{"surface_kitchen": 0.0, "surface_garage": 10.0}])

    def test_every_usage_field_is_assigned(self):
        usages = [
            key
            for key, _label in self.env["property.room"]._fields["usage"].selection
            if f"surface_{key}" in self.env["property.building"]._fields
        ]
        self.assertEqual(len(usages), 17)
        building = self.env["property.building"].create(
            {
                "name": "Test Building All",
                "room_ids": [
                    Command.create({"name": str(index), "usage": usage, "surface": index + 1.0})
                    for index, usage in enumerate(usages)
                ],
            }
        )
        for index, usage in enumerate(usages):
            self.assertEqual(building[f"surface_{usage}"], index + 1.0, usage)

    def test_surface_totals(self):
        building = self.env["property.building"].create(
            {
                "name": "Test Building Totals",
                "surface_cleaned_adm": 100.0,
                "surface_cleaned_ind": 50.0,
                "surface_cleaned_ext": 25.0,
                "surface_derating_int": 70.0,
                "surface_derating_ext": 30.0,
            }
        )
        self.assertRecordValues(building, [{"surface_cleaned_tot": 175.0, "surface_derating": 100.0}])
        building.surface_cleaned_ext = 5.0
        self.assertEqual(building.surface_cleaned_tot, 155.0)

    def test_batch_buildings_keep_their_own_rooms(self):
        buildings = self.env["property.building"].create(
            [
                {"name": "B1", "room_ids": [Command.create({"name": "1", "usage": "office", "surface": 5.0})]},
                {"name": "B2", "room_ids": [Command.create({"name": "1", "usage": "office", "surface": 7.0})]},
            ]
        )
        self.assertEqual(buildings.mapped("surface_office"), [5.0, 7.0])

    def test_batch_buildings_keep_their_own_cleaning_areas(self):
        """PROPERTY-002: floor, window, door and disinsection areas are summed per building."""
        buildings = self.env["property.building"].create(
            [
                {
                    "name": "B1",
                    "room_ids": [
                        Command.create(
                            {
                                "name": "1",
                                "floor_type": "c",
                                "surface": 5.0,
                                "surface_cleaning_floor": 5.0,
                                "surface_cleaning_windows": 1.0,
                                "surface_cleaning_doors": 2.0,
                            }
                        )
                    ],
                },
                {
                    "name": "B2",
                    "room_ids": [
                        Command.create(
                            {
                                "name": "1",
                                "floor_type": "c",
                                "surface": 7.0,
                                "surface_cleaning_floor": 7.0,
                                "surface_cleaning_windows": 3.0,
                                "surface_cleaning_doors": 4.0,
                            }
                        ),
                        Command.create({"name": "2", "floor_type": "w", "surface": 6.0, "surface_cleaning_floor": 6.0}),
                    ],
                },
                {"name": "B3"},
            ]
        )
        self.assertRecordValues(
            buildings,
            [
                {
                    "surface_cleaning_carpet": 5.0,
                    "surface_cleaning_wood": 0.0,
                    "surface_cleaning_linoleum": 0.0,
                    "surface_cleaning_windows": 1.0,
                    "surface_cleaning_doors": 2.0,
                    "surface_disinsection": 10.0,
                },
                {
                    "surface_cleaning_carpet": 7.0,
                    "surface_cleaning_wood": 6.0,
                    "surface_cleaning_linoleum": 0.0,
                    "surface_cleaning_windows": 3.0,
                    "surface_cleaning_doors": 4.0,
                    "surface_disinsection": 26.0,
                },
                {
                    "surface_cleaning_carpet": 0.0,
                    "surface_cleaning_wood": 0.0,
                    "surface_cleaning_linoleum": 0.0,
                    "surface_cleaning_windows": 0.0,
                    "surface_cleaning_doors": 0.0,
                    "surface_disinsection": 0.0,
                },
            ],
        )
        # a batch recompute of all the buildings keeps the values of each one
        self.env.add_to_compute(buildings._fields["surface_cleaning_carpet"], buildings)
        self.env.add_to_compute(buildings._fields["surface_cleaning_windows"], buildings)
        self.env.add_to_compute(buildings._fields["surface_cleaning_doors"], buildings)
        self.env.add_to_compute(buildings._fields["surface_disinsection"], buildings)
        buildings.flush_recordset()
        self.assertEqual(buildings.mapped("surface_cleaning_carpet"), [5.0, 7.0, 0.0])
        self.assertEqual(buildings.mapped("surface_cleaning_windows"), [1.0, 3.0, 0.0])
        self.assertEqual(buildings.mapped("surface_cleaning_doors"), [2.0, 4.0, 0.0])
        self.assertEqual(buildings.mapped("surface_disinsection"), [10.0, 26.0, 0.0])


@tagged("post_install", "-at_install")
class TestRoomUsageType(TransactionCase):
    """PROPERTY-007 / #231: the usage type chosen in the form drives the area totals."""

    def test_usage_type_drives_totals(self):
        office = self.env["room.usage"].create({"name": "Birou", "categ": "office"})
        lobby = self.env["room.usage"].create({"name": "Hol", "categ": "lobby"})
        building = self.env["property.building"].create(
            {
                "name": "B",
                "room_ids": [
                    Command.create({"name": "1", "usage_id": office.id, "surface": 20.0}),
                    Command.create({"name": "2", "usage_id": lobby.id, "surface": 6.0}),
                    Command.create({"name": "3", "surface": 5.0}),
                ],
            }
        )
        self.assertRecordValues(
            building,
            [{"surface_office": 20.0, "surface_lobby": 6.0, "surface_bedroom": 0.0, "surface_common": 6.0}],
        )
        room = building.room_ids[0]
        room.usage_id = lobby
        self.assertRecordValues(building, [{"surface_office": 0.0, "surface_lobby": 26.0, "surface_common": 26.0}])

    def test_usage_type_without_category_keeps_usage(self):
        generic = self.env["room.usage"].create({"name": "Altele"})
        building = self.env["property.building"].create(
            {
                "name": "B2",
                "room_ids": [Command.create({"name": "1", "usage": "garage", "usage_id": generic.id, "surface": 9.0})],
            }
        )
        self.assertEqual(building.room_ids.usage, "garage")
        self.assertEqual(building.surface_garage, 9.0)

    def test_unclassified_room_adds_to_no_total(self):
        """#284: rooms without a usage category are not counted as bedrooms."""
        office = self.env["room.usage"].create({"name": "Birou"})
        building = self.env["property.building"].create(
            {"name": "B3", "room_ids": [Command.create({"name": "1", "usage_id": office.id, "surface": 12.0})]}
        )
        self.assertFalse(building.room_ids.usage)
        self.assertRecordValues(building, [{"surface_bedroom": 0.0, "surface_office": 0.0}])
        office.categ = "office"
        self.assertRecordValues(building, [{"surface_bedroom": 0.0, "surface_office": 12.0}])

    def test_room_usage_menu_edits_room_usage(self):
        action = self.env.ref("deltatech_property.action_property_room_usage")
        self.assertEqual(action.res_model, "room.usage")
