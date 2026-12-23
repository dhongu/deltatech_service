# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    """Copy the followers of lands and buildings to their equipment, which the access
    rules read (new followers are copied when they subscribe)."""
    env = api.Environment(cr, SUPERUSER_ID, {"active_test": False})
    for model in ("property.land", "property.building"):
        for record in env[model].search([]):
            partners = record.message_partner_ids
            if partners:
                record.base_equipment_id._message_subscribe(partner_ids=partners.ids)
