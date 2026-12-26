# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tools import SQL

MENUS = (
    "menu_property_app",
    "menu_property",
    "menu_property_info",
    "menu_property_reports",
    "menu_property_config",
)


def migrate(cr, version):
    """The main menus were declared in the ``base`` namespace: move their xmlids here,
    so the records (and their translations) are kept."""
    cr.execute(
        SQL(
            """
            UPDATE ir_model_data
               SET module = 'deltatech_property'
             WHERE module = 'base'
               AND model = 'ir.ui.menu'
               AND name IN %s
            """,
            MENUS,
        )
    )
