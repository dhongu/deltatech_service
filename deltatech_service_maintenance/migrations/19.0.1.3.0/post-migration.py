# © 2026 Terrabit
from odoo.tools import SQL


def migrate(cr, version):
    # Up to 19.0.1.2.10 the notification, service order and warranty sequences belonged to
    # the company that installed the module: in any other company the documents kept the
    # name "New" (or no name, for warranties). The sequences are shared by all companies.
    cr.execute(
        SQL(
            """
            UPDATE ir_sequence SET company_id = NULL
             WHERE id IN (
                SELECT res_id FROM ir_model_data
                 WHERE module = 'deltatech_service_maintenance'
                   AND model = 'ir.sequence'
                   AND name IN ('sequence_notification', 'sequence_order', 'sequence_warranty')
             )
            """
        )
    )
