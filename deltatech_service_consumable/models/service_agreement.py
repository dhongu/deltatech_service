# ©  2015-2021 Deltatech
# See README.rst file on addons root folder for license details


from odoo import fields, models
from odoo.tools.safe_eval import safe_eval


class ServiceAgreement(models.Model):
    _inherit = "service.agreement"

    total_costs = fields.Float(string="Total Cost", readonly=True)  # se va calcula din suma avizelor
    total_percent = fields.Float(string="Total percent", readonly=True)  # se va calcula (consum/factura)*100

    def picking_button(self):
        self.ensure_one()
        get_param = self.env["ir.config_parameter"].sudo().get_param
        picking_type_id = safe_eval(get_param("service.picking_type_for_service", "False"))

        pickings = self.env["stock.picking"].search([("agreement_id", "in", self.ids), ("state", "=", "done")])
        context = {
            "default_agreement_id": self.id,
            "default_picking_type_code": "outgoing",
            "default_picking_type_id": picking_type_id,
            "default_state": "done",
        }
        return {
            "domain": "[('id','in', [" + ",".join(map(str, pickings.ids)) + "])]",
            "name": self.env._("Delivery for service"),
            "view_type": "form",
            "view_mode": "list,form",
            "res_model": "stock.picking",
            "view_id": False,
            "context": context,
            "type": "ir.actions.act_window",
        }

    def _get_cost_pickings(self):
        """Transfers that make up the cost of the agreement: the done deliveries of the
        service operation type and their returns, whatever the delivery address.

        The validation of a transfer and compute_costs() must use the same transfers,
        otherwise a recompute changes the cost.
        """
        self.ensure_one()
        get_param = self.env["ir.config_parameter"].sudo().get_param
        picking_type_id = safe_eval(get_param("service.picking_type_for_service", "False"))
        return (
            self.env["stock.picking"]
            .sudo()
            ._search_service_pickings(picking_type_id, [("agreement_id", "=", self.id), ("state", "=", "done")])
        )

    def compute_costs(self):
        """
        Used to recompute costs from pickings, if necessary.
        The costs are added at each validation of a picking from _get_cost_pickings()
        (see button_validate function)
        :return: nothing
        """
        for agreement in self:
            value = agreement._get_cost_pickings().move_ids._get_service_signed_value()
            agreement.write({"total_costs": value})

    def compute_percent(self):
        for agreement in self:
            if agreement.total_invoiced:
                total_percent = round(((-1 * agreement.total_costs) / agreement.total_invoiced) * 100, 2)
            else:
                total_percent = 0.0
            agreement.write({"total_percent": total_percent})
