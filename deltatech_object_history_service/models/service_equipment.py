# ©  2023-now Deltatech
# See README.rst file on addons root folder for license details


from odoo import fields, models


class ServiceEquipment(models.Model):
    _inherit = "service.equipment"

    history_count = fields.Integer(compute="_compute_history_number")

    def open_history(self):
        self.ensure_one()
        res = {
            "res_model": "object.history",
            "target": "current",
            "type": "ir.actions.act_window",
            "view_mode": "list,form",
            "name": self.env._("History"),
            "domain": [["res_id", "=", self.id], ["res_model", "=", "service.equipment"]],
            "context": {"default_res_id": self.id, "default_res_model": "service.equipment"},
        }
        return res

    def _compute_history_number(self):
        counts = dict(
            self.env["object.history"]._read_group(
                [("res_model", "=", "service.equipment"), ("res_id", "in", self.ids)],
                groupby=["res_id"],
                aggregates=["__count"],
            )
        )
        for record in self:
            record.history_count = counts.get(record.id, 0)
