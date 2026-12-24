# ©  2015-2022 Deltatech
# See README.rst file on addons root folder for license details

from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import fields, models
from odoo.exceptions import UserError


class ServiceCycle(models.Model):
    _name = "service.cycle"
    _description = "Cycle"

    name = fields.Char(string="Cycle", translate=True)
    value = fields.Integer(string="Value")
    unit = fields.Selection(
        [("day", "Day"), ("week", "Week"), ("month", "Month"), ("year", "Year")],
        string="Unit Of Measure",
        required=True,
        help="Unit of Measure for Cycle.",
    )

    def get_cycle(self):
        self.ensure_one()
        if self.unit == "day":
            return timedelta(days=self.value)
        if self.unit == "week":
            return timedelta(weeks=self.value)
        if self.unit == "month":
            return relativedelta(months=+self.value)  # monthdelta(self.value)
        if self.unit == "year":
            return relativedelta(years=+self.value)
        # records saved before the unit became required may still have it empty
        raise UserError(
            self.env._(
                "The cycle %s has no unit of measure. Set it in Service / Configuration / Cycle.",
                self.display_name,
            )
        )
