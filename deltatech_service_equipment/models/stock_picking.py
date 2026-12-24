# ©  2026 Deltatech
# See README.rst file on addons root folder for license details


from odoo import api, models


class StockPicking(models.Model):
    _inherit = "stock.picking"

    @api.model
    def _search_service_pickings(self, picking_type_id, domain):
        """Transfers of the service operation type matching ``domain``, plus their returns.

        The return wizard gives a return the return operation type, not the service one,
        so returns (and returns of returns) are followed through ``return_id``.
        """
        pickings = self.search(domain + [("picking_type_id", "=", picking_type_id)])
        returns = pickings
        while returns:
            returns = self.search(domain + [("return_id", "in", returns.ids)]) - pickings
            pickings |= returns
        return pickings
