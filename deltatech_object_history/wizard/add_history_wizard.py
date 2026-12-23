# ©  2023-now Deltatech
# See README.rst file on addons root folder for license details


from odoo import api, fields, models
from odoo.exceptions import UserError


class HistoryAddRecord(models.TransientModel):
    _name = "history.add.wizard"
    _description = "Add history record wizard"

    name = fields.Char(string="Name")
    description = fields.Html(string="Description")
    res_model = fields.Char("Resource Model", readonly=False)
    res_id = fields.Many2oneReference("Resource ID", model_field="res_model", readonly=False)
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        index=True,
        change_default=True,
        default=lambda self: self.env.company,
    )

    @api.model
    def default_get(self, fields_list):
        defaults = super().default_get(fields_list)
        active_id = self.env.context.get("active_id", False)
        active_model = self.env.context.get("active_model", False)
        if active_id and active_model:
            defaults["res_id"] = active_id
            defaults["res_model"] = active_model
        else:
            raise UserError(self.env._("Object not found"))
        return defaults

    def add_history(self):
        if self.res_id and self.res_model:
            values = {
                "active": True,
                "name": self.name,
                "description": self.description,
                "res_model": self.res_model,
                "res_id": self.res_id,
            }
            # the same partner and parent name as a row added from the History button
            history = self.env["object.history"].with_context(
                default_res_model=self.res_model, default_res_id=self.res_id
            )
            values.update(history.default_get(["res_model", "res_id", "partner_id", "object_name"]))
            res = self.env["object.history"].create(values)
            return res
        return False
