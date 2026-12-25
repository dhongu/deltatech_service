# ©  2008-2018 Deltatech
# See README.rst file on addons root folder for license details


from odoo import fields, models
from odoo.exceptions import UserError


class AccountInvoice(models.Model):
    _inherit = "account.move"

    # un consum eliberat la anulare a fost sters: perioada lui se pregateste si se factureaza din nou
    service_consumption_deleted = fields.Boolean(
        string="Service Consumption Deleted After Cancel", readonly=True, copy=False
    )

    def _get_service_consumptions(self):
        # sudo: anularea/stergerea unei facturi sau a unei plati o poate face si un utilizator
        # doar cu drepturi de contabilitate, fara acces la modulul de service;
        # consumurile sunt limitate la facturile curente, deci si la companiile lor
        return self.env["service.consumption"].sudo().search([("invoice_id", "in", self.ids)])

    def button_cancel(self):
        # Odoo 19 nu are action_cancel pe account.move: butonul nativ apeleaza button_cancel
        res = super().button_cancel()
        # factura anulata nu mai e "ultima factura": next_date_invoice se recalculeaza din ultima
        # factura postata ramasa (sau din data contractului)
        agreements = self.env["service.agreement"].sudo().search([("last_invoice_id", "in", self.ids)])
        agreements.write({"last_invoice_id": False})
        # citirea ruleaza acum compute-ul, care completeaza si last_invoice_id
        agreements.mapped("next_date_invoice")
        consumptions = self._get_service_consumptions()
        if consumptions:
            for consumption in consumptions:
                consumption.canceled_invoice_ids |= consumption.invoice_id
            consumptions.write({"state": "draft", "invoice_id": False})
            consumptions.agreement_id.compute_totals()
        return res

    def button_draft(self):
        # o factura anulata si redeschisa isi reia consumurile eliberate la anulare; daca ele au
        # intre timp alta factura, redeschiderea ar factura serviciul de doua ori
        canceled = self.filtered(lambda move: move.state == "cancel")
        without_consumption = canceled.filtered("service_consumption_deleted")
        if without_consumption:
            raise UserError(
                self.env._(
                    "The service consumptions of the canceled invoice %(invoices)s were deleted, so it cannot be "
                    "reset to draft. Prepare the billing of the period again and create a new invoice, or use the "
                    "invoice already created for it.",
                    invoices=", ".join(without_consumption.mapped("display_name")),
                )
            )
        consumptions = (
            self.env["service.consumption"].sudo().search([("canceled_invoice_ids", "in", canceled.ids)])
            if canceled
            else self.env["service.consumption"]
        )
        billed_again = consumptions.filtered("invoice_id")
        if billed_again:
            raise UserError(
                self.env._(
                    "The consumptions of the canceled invoice are already on another invoice (%(invoices)s). "
                    "The canceled invoice cannot be reset to draft.",
                    invoices=", ".join(billed_again.invoice_id.mapped("display_name")),
                )
            )
        if any(len(consumption.canceled_invoice_ids & canceled) > 1 for consumption in consumptions):
            raise UserError(
                self.env._(
                    "Some of the selected canceled invoices have the same service consumptions. "
                    "Reset to draft only the invoice you want to keep."
                )
            )
        res = super().button_draft()
        for move in canceled:
            released = consumptions.filtered(lambda c, m=move: m in c.canceled_invoice_ids and not c.invoice_id)
            released.write({"state": "done", "invoice_id": move.id})
        consumptions.agreement_id.compute_totals()
        return res

    def unlink(self):
        consumptions = self._get_service_consumptions()
        if consumptions:
            consumptions.write({"state": "draft"})
            consumptions.agreement_id.compute_totals()
        return super().unlink()

    def _post(self, soft=True):
        # toate caile de postare ajung aici: butonul (action_post), lista de facturi, asistentul de
        # confirmare si postarea automata; cu soft=True facturile viitoare raman in ciorna si nu
        # sunt in rezultat, deci scadenta lor avanseaza abia la postarea reala
        posted = super()._post(soft=soft)
        # sudo: postarea o poate face si un utilizator fara drepturi pe contracte
        agreements = self.env["service.agreement"].sudo()
        last_invoices = {}
        for invoice in posted.sudo():
            if invoice.move_type in ("out_invoice", "out_refund"):
                invoice_agreements = invoice.invoice_line_ids.agreement_line_id.agreement_id
                if invoice.move_type == "out_invoice":
                    for agreement in invoice_agreements:
                        last_invoices.setdefault(agreement, self.env["account.move"].sudo())
                        last_invoices[agreement] |= invoice
                agreements |= invoice_agreements

        for agreement, invoices in last_invoices.items():
            # ultima factura este cea mai noua dupa data, nu ultima postata: o factura mai veche
            # postata ulterior ar da inapoi data urmatoarei facturi
            invoices |= agreement.last_invoice_id.filtered(lambda move: move.state == "posted")
            agreement.last_invoice_id = invoices.sorted(lambda move: (move.invoice_date, move.id))[-1]
        agreements.compute_totals()
        return posted


class AccountInvoiceLine(models.Model):
    _inherit = "account.move.line"

    agreement_line_id = fields.Many2one("service.agreement.line", string="Service Agreement Line")
    agreement_id = fields.Many2one("service.agreement", related="agreement_line_id.agreement_id", store=True)
