# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa consultant (RO) și pentru readme/USAGE.md (EN), plus GIF-ul demo.
# Fluxul: nomenclatoarele (destinațiile clădirii) -> terenul (cadastru, suprafață și preț) ->
# clădirea (destinație, achiziție, dotări, încăperi, istoric chiriași) -> încăperea (dimensiuni,
# chiriaș, suprafața de dezinsecție) -> lista încăperilor grupată pe utilizare.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_property,deltatech_doc_screenshots \
#       --test-tags=/deltatech_property:TestPropertyScreenshots --stop-after-init
import unittest
from datetime import date

from odoo import Command
from odoo.tests import HttpCase, tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# grupează lista încăperilor după „Utilizare” din panoul de filtre (eticheta depinde de limbă)
GROUP_BY_USAGE = """
(async () => {
    const wait = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector('.o_searchview_dropdown_toggler').click();
    await wait(600);
    const items = [...document.querySelectorAll('.o_group_by_menu .o-dropdown-item')];
    const item = items.find((el) => /^\\s*(Utilizare|Usage)\\s*$/.test(el.textContent));
    if (item) { item.click(); await wait(800); }
    document.querySelector('.o_searchview_dropdown_toggler').click();
    await wait(400);
    document.querySelectorAll('.o_group_header').forEach((h) => h.click());
    await wait(800);
})()
"""

TABS = {
    "general": {"ro_RO": "General", "en_US": "General"},
    "surfaces": {"ro_RO": "Suprafețe", "en_US": "Surfaces"},
    "acquisition": {"ro_RO": "Achiziție", "en_US": "Acquisition"},
    "structure": {"ro_RO": "Structură", "en_US": "Structure"},
    "rooms": {"ro_RO": "Încăperi", "en_US": "Rooms"},
    "history": {"ro_RO": "Istoric", "en_US": "History"},
}


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPropertyScreenshots(ScreenshotCase or HttpCase):
    screenshots_module = "deltatech_property"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.env = cls.env(su=True)
        company = cls.prepare_ro_company(name="Demo Imobiliare SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id, "tz": "Europe/Bucharest"})
        admin.partner_id.name = "Andrei Popescu"
        admin.group_ids = [Command.link(env.ref("maintenance.group_equipment_manager").id)]

        ro = env.ref("base.ro")
        state_b = env["res.country.state"].search([("country_id", "=", ro.id), ("code", "=", "B")], limit=1)

        # nomenclatoarele cu coduri (Configurări)
        Region = env["property.region"]
        cls.region = Region.create({"cod": "08", "name": "București-Ilfov"})
        Region.create({"cod": "01", "name": "Nord-Est"})
        Acquisition = env["property.acquisition"]
        acq_buy = Acquisition.create({"cod": "01", "name": "Cumpărare"})
        acq_build = Acquisition.create({"cod": "02", "name": "Construcție proprie"})
        Acquisition.create({"cod": "03", "name": "Donație"})
        Purpose = env["property.building.purpose"]
        purpose_office = Purpose.create({"cod": "10", "name": "Birouri"})
        purpose_hq = Purpose.create({"cod": "1001", "name": "Sediu administrativ", "parent_id": purpose_office.id})
        Purpose.create({"cod": "1002", "name": "Birouri închiriate", "parent_id": purpose_office.id})
        purpose_storage = Purpose.create({"cod": "20", "name": "Depozitare"})
        Purpose.create({"cod": "2001", "name": "Depozit logistic", "parent_id": purpose_storage.id})
        land_categ = env["property.land.categ"].create({"cod": "CC", "name": "Curți-construcții"})
        building_categ = env["property.building.categ"].create({"cod": "C1", "name": "Clădire de birouri"})
        Usage = env["room.usage"]
        usage_office = Usage.create({"name": "Birou", "categ": "office"})
        usage_meeting = Usage.create({"name": "Sală de ședințe", "categ": "meeting"})
        usage_lobby = Usage.create({"name": "Hol", "categ": "lobby"})
        usage_sanitary = Usage.create({"name": "Grup sanitar", "categ": "sanitary"})

        Partner = env["res.partner"]
        softline = Partner.create({"name": "Softline Consulting SRL", "city": "București", "country_id": ro.id})
        atelier = Partner.create({"name": "Atelier Grafic SRL", "city": "București", "country_id": ro.id})
        address = {
            "street": "Str. Fabricii nr. 12",
            "city": "București",
            "zip": "060821",
            "country_id": ro.id,
            "state_id": state_b.id or False,
            "latitude": 44.44012,
            "longitude": 26.03718,
            "region_id": cls.region.id,
            "owner_id": company.partner_id.id,
            "responsible_id": admin.partner_id.id,
            "type_prop": "patrimony",
        }
        cls.land = env["property.land"].create(
            {
                "name": "Teren Str. Fabricii 12",
                **address,
                "asset_number": "2.1.1-0007",
                "location_type": "I",
                "tarla": "T 45",
                "parcela": "P 312/2",
                "sector": "12",
                "bloc_fizic": "1",
                "carte": "CF 230145 București Sector 6",
                "categ_id": land_categ.id,
                "acquisition_mode_id": acq_buy.id,
                "date_acquisition": date(2018, 3, 15),
                "doc_acquisition": "Contract vânzare-cumpărare nr. 1452/15.03.2018",
                "property_value_at_purchase": 410000,
                "surface": 2400,
                "price": 180,
            }
        )
        team = env.ref("maintenance.equipment_team_maintenance", raise_if_not_found=False)
        cls.building = env["property.building"].create(
            {
                "name": "Clădire birouri Fabricii 12",
                **address,
                "asset_number": "1.2.1-0023",
                "land_id": cls.land.id,
                "categ_id": building_categ.id,
                "purpose_parent_id": purpose_office.id,
                "purpose_id": purpose_hq.id,
                "data_pif": date(2019, 9, 1),
                "parking_space": 24,
                "occupants": 85,
                "occupied_date": date(2019, 10, 1),
                "finished": True,
                "furniture_at_occupation": "Full",
                "market_rent_value": 38000,
                "reevaluation_date": date(2024, 12, 31),
                "reevaluation_value": 6850000,
                "martket_similar_value": 7200000,
                "monthly_average_winter": 21500,
                "monthly_average_summer": 14800,
                "acquisition_mode_id": acq_build.id,
                "date_acquisition": date(2019, 9, 1),
                "doc_acquisition": "PV de recepție nr. 87/01.09.2019",
                "property_value_at_purchase": 5900000,
                "surface": 1850,
                "maintenance_team_type": "internal",
                "maintenance_team_id": team.id if team else False,
                "roof_structure": "bituminous",
                "features_ids": [
                    Command.create({"categ": "E", "number": 18, "observation": "Verificate în martie 2026"}),
                    Command.create({"categ": "H", "number": 4, "observation": "Câte doi pe fiecare etaj"}),
                    Command.create({"categ": "M", "number": 3}),
                    Command.create({"categ": "A", "number": 42, "observation": "Split-uri în birouri"}),
                ],
                "history_ids": [
                    Command.create(
                        {
                            "tenant_id": atelier.id,
                            "from_date": date(2020, 2, 1),
                            "to_date": date(2023, 12, 31),
                            "note": "Contract nr. 12/2020, etajul 1",
                        }
                    ),
                    Command.create(
                        {
                            "tenant_id": softline.id,
                            "from_date": date(2024, 1, 1),
                            "note": "Contract nr. 3/2024, birourile 1.01 și 1.02",
                        }
                    ),
                ],
            }
        )
        Room = env["property.room"]
        rooms = [
            ("P.01", "p", usage_lobby, 64.0, 3.2, 36.0, "l", 60.0, False),
            ("P.02", "p", usage_meeting, 38.0, 3.2, 25.0, "w", 36.0, False),
            ("P.03", "p", usage_sanitary, 18.0, 3.2, 17.0, "l", 16.0, False),
            ("1.01", "1", usage_office, 42.5, 2.8, 27.0, "c", 40.0, softline),
            ("1.02", "1", usage_office, 36.0, 2.8, 24.0, "c", 34.0, softline),
        ]
        for name, level, usage, surface, height, perimeter, floor, floor_clean, tenant in rooms:
            room = Room.create(
                {
                    "name": name,
                    "building_id": cls.building.id,
                    "level": level,
                    "usage_id": usage.id,
                    "surface": surface,
                    "height": height,
                    "perimeter": perimeter,
                    "floor_type": floor,
                    "surface_cleaning_floor": floor_clean,
                    "surface_cleaning_doors": 4.2,
                    "surface_cleaning_windows": 9.6,
                    "rented_room": bool(tenant),
                    "tenant_id": tenant.id if tenant else False,
                    "technical_condition": "5",
                }
            )
            if name == "1.01":
                cls.room = room
        env.flush_all()

    def _ref(self, xmlid):
        return self.env.ref(xmlid).id

    def _form_url(self, record, action, menu):
        return (
            f"id={record.id}&action={self._ref(action)}&menu_id={self._ref(menu)}&model={record._name}&view_type=form"
        )

    def _land_url(self):
        return self._form_url(
            self.land, "deltatech_property.action_property_land", "deltatech_property.menu_property_land"
        )

    def _building_url(self):
        return self._form_url(
            self.building, "deltatech_property.action_property_building", "deltatech_property.menu_property_building"
        )

    def _room_url(self):
        return self._form_url(
            self.room, "deltatech_property.action_property_room", "deltatech_property.menu_property_room"
        )

    def _shots(self):
        act_purpose = self._ref("deltatech_property.action_property_building_purpose")
        menu_purpose = self._ref("deltatech_property.menu_property_building_purpose")
        act_room = self._ref("deltatech_property.action_property_room")
        menu_room = self._ref("deltatech_property.menu_property_room")
        return [
            {
                "url": f"action={act_purpose}&menu_id={menu_purpose}&model=property.building.purpose&view_type=list",
                "name": "01_destinatii_cladire.png",
                "wait": ".o_list_view",
            },
            {
                "url": self._land_url(),
                "name": "02_teren_general.png",
                "wait": ".o_form_view",
                "highlight": [
                    "div[name='location_type']",
                    "div[name='tarla']",
                    "div[name='parcela']",
                    "div[name='carte']",
                    "button[name='show_map']",
                ],
            },
            {
                "url": self._land_url(),
                "name": "03_teren_suprafete.png",
                "wait": ".o_form_view",
                "click_tab": TABS["surfaces"],
                "highlight": ["div[name='surface']", ".o_field_widget[name='price']", "div[name='total_price']"],
            },
            {
                "url": self._building_url(),
                "name": "04_cladire_general.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='land_id']", "div[name='purpose_parent_id']", "div[name='purpose_id']"],
            },
            {
                "url": self._building_url(),
                "name": "05_cladire_achizitie.png",
                "wait": ".o_form_view",
                "click_tab": TABS["acquisition"],
                "highlight": [
                    "div[name='acquisition_mode_id']",
                    "div[name='date_acquisition']",
                    "div[name='doc_acquisition']",
                    "div[name='property_value_at_purchase']",
                ],
            },
            {
                "url": self._building_url(),
                "name": "06_cladire_dotari.png",
                "wait": ".o_form_view",
                "click_tab": TABS["structure"],
                "highlight": ["div[name='features_ids'] .o_list_renderer"],
            },
            {
                "url": self._building_url(),
                "name": "07_cladire_incaperi.png",
                "wait": ".o_form_view",
                "click_tab": TABS["rooms"],
                "highlight": ["div[name='room_ids'] .o_list_renderer"],
            },
            {
                "url": self._room_url(),
                "name": "08_incapere.png",
                "wait": ".o_form_view",
                "highlight": [
                    ".o_field_widget[name='surface']",
                    "div[name='floor_type']",
                    "div[name='rented_room']",
                    "div[name='tenant_id']",
                ],
            },
            {
                "url": self._room_url(),
                "name": "09_incapere_suprafete.png",
                "wait": ".o_form_view",
                "click_tab": TABS["surfaces"],
                "highlight": ["div[name='surface_disinsection']", "div[name='surface_cleaning_floor']"],
            },
            {
                "url": self._building_url(),
                "name": "10_cladire_istoric.png",
                "wait": ".o_form_view",
                "click_tab": TABS["history"],
                "highlight": ["div[name='history_ids'] .o_list_renderer"],
            },
            {
                "url": f"action={act_room}&menu_id={menu_room}&model=property.room&view_type=list",
                "name": "11_incaperi_grupate.png",
                "wait": ".o_list_view",
                "eval": GROUP_BY_USAGE,
                "eval_wait": 1500,
                "highlight": [".o_searchview_facet"],
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US")

    # --- GIF demo -------------------------------------------------------------------------------

    def _gif_steps(self):
        return [
            {"goto": self._land_url()},
            {
                "caption": {
                    "ro_RO": "Terenul are datele cadastrale și coordonatele",
                    "en_US": "The land keeps its cadastral data and coordinates",
                },
                "move": "div[name='carte']",
                "hold": 2200,
            },
            {
                "goto": self._building_url(),
                "caption": {
                    "ro_RO": "Clădirea stă pe teren și are o destinație",
                    "en_US": "The building sits on the land and has a purpose",
                },
                "move": "div[name='purpose_id']",
                "hold": 2200,
            },
            {
                "caption": {
                    "ro_RO": "Încăperile se trec direct pe clădire",
                    "en_US": "Rooms are listed right on the building",
                },
                "click": {
                    "ro_RO": "button.nav-link:has-text('Încăperi')",
                    "en_US": "button.nav-link:has-text('Rooms')",
                },
                "hold": 2200,
            },
            {
                "goto": self._room_url(),
                "caption": {
                    "ro_RO": "Fiecare încăpere își calculează suprafața de dezinsecție",
                    "en_US": "Each room computes its disinsection area",
                },
                "click": {
                    "ro_RO": "button.nav-link:has-text('Suprafețe')",
                    "en_US": "button.nav-link:has-text('Surfaces')",
                },
                "hold": 2500,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        # EN -> static/description/en/demo.gif (limba paginii de Apps)
        self.capture_gif(self._gif_steps(), lang="en_US", viewport=(1400, 760), scale=0.64)
