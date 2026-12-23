# ©  2015-2022 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import api, fields, models


class ServiceOrder(models.Model):
    _inherit = "service.order"

    emplacement = fields.Char(string="Emplacement", readonly=True)
    agreement_id = fields.Many2one("service.agreement", string="Service Agreement", readonly=True)

    @api.onchange("equipment_id")
    def onchange_equipment_id_agreement(self):
        self.agreement_id = self.equipment_id.agreement_id

    @api.model_create_multi
    def create(self, vals_list):
        # an order created outside a notification or an equipment gets no agreement from the context
        for vals in vals_list:
            equipment_id = vals.get("equipment_id") or self.env.context.get("default_equipment_id")
            if equipment_id and not vals.get("agreement_id"):
                vals["agreement_id"] = self.env["service.equipment"].browse(equipment_id).agreement_id.id
        return super().create(vals_list)
