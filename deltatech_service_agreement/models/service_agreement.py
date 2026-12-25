# ©  2008-2018 Deltatech
# See README.rst file on addons root folder for license details

import logging

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class ServiceAgreement(models.Model):
    _name = "service.agreement"
    _description = "Service Agreement"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string="Reference", index=True, default="/", copy=False)

    description = fields.Char(string="Description", copy=False)

    date_agreement = fields.Date(
        string="Agreement Date",
        default=fields.Date.today,
        copy=False,
    )

    final_date = fields.Date(string="Final Date", copy=False)

    partner_id = fields.Many2one("res.partner", string="Partner", required=True)

    company_id = fields.Many2one(
        "res.company",
        string="Company",
        default=lambda self: self.env.company,
        required=True,
    )
    company_currency_id = fields.Many2one("res.currency", string="Company Currency", related="company_id.currency_id")

    agreement_line = fields.One2many(
        "service.agreement.line",
        "agreement_id",
        string="Agreement Lines",
        copy=True,
    )

    state = fields.Selection(
        [("draft", "Draft"), ("open", "In Progress"), ("closed", "Terminated")],
        string="Status",
        index=True,
        readonly=True,
        default="draft",
        copy=False,
    )

    type_id = fields.Many2one(
        "service.agreement.type",
        string="Type",
    )

    # interval de facturare

    # interval revizii

    # valoare contract ???

    display_name = fields.Char(compute="_compute_display_name")

    invoice_mode = fields.Selection(
        [
            ("none", "Not defined"),
            ("service", "Group by service"),
            ("detail", "Detail"),
        ],
        string="Invoice Mode",
        default="none",
    )

    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )

    cycle_id = fields.Many2one(
        "service.cycle",
        string="Billing Cycle",
        required=True,
    )

    invoice_day = fields.Integer(
        string="Invoice Day",
        help="""Day of the month, set -1 for the last day of the month.
                                 If it's positive, it gives the day of the month. Set 0 for net days .""",
    )

    prepare_invoice_day = fields.Integer(
        string="Prepare Invoice Day",
        default=-1,
        help="""Day of the month, set -1 for the last day of the month.
                                 If it's positive, it gives the day of the month. Set 0 for net days .""",
    )

    # se va seta automat la postarea facturii. Am scos  # compute="_compute_last_invoice_id")
    last_invoice_id = fields.Many2one("account.move", string="Last Invoice")
    last_date_invoice = fields.Date(string="Last Invoice Date", compute="_compute_next_date_invoice", store=True)
    next_date_invoice = fields.Date(string="Next Invoice Date", compute="_compute_next_date_invoice", store=True)

    payment_term_id = fields.Many2one("account.payment.term", string="Payment Terms")

    total_invoiced = fields.Float(string="Total invoiced", readonly=True)
    total_consumption = fields.Float(string="Total consumption", readonly=True)
    unpaid_invoices = fields.Integer(string="Unpaid invoices", compute="_compute_unpaid_invoices")

    invoicing_status = fields.Selection(
        [
            ("", "N/A"),
            ("unmade", "Unmade"),
            ("progress", "In progress"),
            ("done", "Done"),
        ],
        string="Invoicing Status",
        # compute="_compute_invoicing_status",
        store=True,
    )

    billing_automation = fields.Selection(
        [("auto", "Auto"), ("manual", "Manual")],
        string="Billing automation",
        default="manual",
    )

    notes = fields.Text(string="Notes")

    user_id = fields.Many2one(
        "res.users",
        string="Salesperson",
        tracking=True,
        default=lambda self: self.env.user,
    )

    group_id = fields.Many2one(
        "service.agreement.group",
        string="Service Group",
    )

    doc_count = fields.Integer(string="Number of documents attached", compute="_compute_attached_docs")

    is_locked = fields.Boolean()

    _name_uniq = models.Constraint(
        "unique(name, partner_id, company_id)",
        "Reference must be unique!",
    )

    def _compute_attached_docs(self):
        for task in self:
            task.doc_count = self.env["ir.attachment"].search_count(
                [("res_model", "=", "service.agreement"), ("res_id", "=", task.id)]
            )

    def attachment_tree_view(self):
        domain = [
            "&",
            ("res_model", "=", "service.agreement"),
            ("res_id", "in", self.ids),
        ]

        return {
            "name": self.env._("Attachments"),
            "domain": domain,
            "res_model": "ir.attachment",
            "type": "ir.actions.act_window",
            "view_id": False,
            "view_mode": "kanban,list,form",
            "limit": 80,
            "context": f"{{'default_res_model': '{self._name}','default_res_id': {self.id}}}",
        }

    def show_invoices(self):
        action = self.env["ir.actions.actions"]._for_xml_id("deltatech_service_agreement.action_service_invoice")
        domain = [
            ("invoice_line_ids.agreement_id", "=", self.id),
            ("state", "=", "posted"),
            ("move_type", "=", "out_invoice"),
        ]
        invoices = self.env["account.move"].search(domain)
        action["domain"] = [("id", "=", invoices.ids)]
        return action

    def show_unpaid_invoices(self):
        action = self.env["ir.actions.actions"]._for_xml_id("account.action_move_out_invoice_type")
        domain = [
            ("partner_id", "=", self.partner_id.commercial_partner_id.id),
            ("state", "=", "posted"),
            ("move_type", "=", "out_invoice"),
            ("payment_state", "in", ["not_paid", "partial"]),
        ]
        invoices = self.env["account.move"].search(domain)
        action["domain"] = [("id", "=", invoices.ids)]
        return action

    def _compute_unpaid_invoices(self):
        for agreement in self:
            partner_id = agreement.partner_id.commercial_partner_id
            invoice_count = self.env["account.move"].search_count(
                [
                    ("partner_id", "=", partner_id.id),
                    ("move_type", "=", "out_invoice"),
                    ("payment_state", "in", ["not_paid", "partial"]),
                    ("state", "=", "posted"),
                ]
            )
            agreement.unpaid_invoices = invoice_count

    def compute_totals(self):
        for agreement in self:
            total_consumption = 0.0
            total_invoiced = 0.0
            consumptions = self.env["service.consumption"].search([("agreement_id", "=", agreement.id)])
            invoices = self.env["account.move"]
            for consumption in consumptions:
                if consumption.state == "done":
                    total_consumption += consumption.revenues
                    invoices |= consumption.invoice_id
            # notele de credit de stornare ale facturilor contractului se scad din total
            invoices |= self.env["account.move"].search(
                [("reversed_entry_id", "in", invoices.ids), ("move_type", "=", "out_refund")]
            )
            agreement_lines = agreement.with_context(test_active=False).agreement_line
            for invoice in invoices:
                if invoice.state == "posted":
                    # total_invoiced e in moneda companiei: se ia valoarea inregistrata in contabilitate
                    # (balance, cu semn: negativ pe venit), nu o reconversie la cursul zilei
                    for line in invoice.invoice_line_ids:
                        if line.display_type == "product" and line.agreement_line_id in agreement_lines:
                            total_invoiced -= line.balance
            agreement.write(
                {
                    "total_invoiced": total_invoiced,
                    "total_consumption": total_consumption,
                }
            )

    # TODO: de legat acest contract la un cont analitic ...
    @api.depends(
        "last_invoice_id",
        "last_invoice_id.invoice_date",
        "date_agreement",
        "cycle_id",
        "cycle_id.value",
        "cycle_id.unit",
        "invoice_day",
    )
    def _compute_next_date_invoice(self):
        # query = """
        #     select distinct *
        #         from  (
        #             select am.id, aml.agreement_id,
        #                    rank() over (partition by aml.agreement_id  order by am.date desc) as rnk
        #             from account_move as am
        #             join account_move_line as aml on am.id = aml.move_id
        #             where am.state = 'posted' and move_type = 'out_invoice' and  agreement_line_id is not null
        #         ) as ts
        #
        #         where rnk = 1 ;
        # """

        for agreement in self:
            if not agreement.last_invoice_id:
                domain = [
                    ("invoice_line_ids.agreement_id", "=", agreement.id),
                    ("state", "=", "posted"),
                    ("move_type", "=", "out_invoice"),
                ]
                agreement.last_invoice_id = self.env["account.move"].search(domain, order="date desc, id desc", limit=1)

            if agreement.last_invoice_id:
                invoice_date = agreement.last_invoice_id.invoice_date
                agreement.last_date_invoice = invoice_date
            else:
                invoice_date = agreement.date_agreement
                agreement.last_date_invoice = False

            if invoice_date and agreement.cycle_id:
                next_date = invoice_date + agreement.cycle_id.get_cycle()
                if agreement.invoice_day < 0:
                    next_first_date = next_date + relativedelta(day=1, months=1)  # Getting 1st of next month
                    next_date = next_first_date + relativedelta(days=agreement.invoice_day)
                if agreement.invoice_day > 0:
                    next_date += relativedelta(day=agreement.invoice_day, months=0)

                agreement.next_date_invoice = next_date  # fields.Date.to_string(next_date)
            else:
                agreement.next_date_invoice = False

    @api.depends("name", "date_agreement", "partner_id.name")
    @api.depends_context("formatted_display_name", "uid")
    def _compute_display_name(self):
        date_format = self.env["res.lang"]._get_data(code=self.env.user.lang).date_format or "%m/%d/%Y"
        formatted = self.env.context.get("formatted_display_name")
        for agreement in self:
            if formatted:
                details = " · ".join(
                    part
                    for part in (
                        agreement.partner_id.name,
                        agreement.date_agreement and agreement.date_agreement.strftime(date_format),
                    )
                    if part
                )
                name = agreement.name or ""
                agreement.display_name = f"{name}\t--{details}--" if details else name
            elif agreement.date_agreement:
                agreement.display_name = agreement.name + " / " + agreement.date_agreement.strftime(date_format)
            else:
                agreement.display_name = agreement.name

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if ("name" not in vals) or (vals.get("name") in ("/", False)):
                sequence_agreement = self.env.ref("deltatech_service_agreement.sequence_agreement")
                if sequence_agreement:
                    vals["name"] = sequence_agreement.next_by_id()
        return super().create(vals_list)

    def contract_close(self):
        return self.write({"state": "closed"})

    def contract_open(self):
        return self.write({"state": "open"})

    def contract_draft(self):
        return self.write({"state": "draft"})

    def unlink(self):
        for item in self:
            if item.state != "draft":
                raise UserError(self.env._("You cannot delete a service agreement which is not draft."))
        return super().unlink()

    def get_agreements_auto_billing(self):
        agreements = self.search([("billing_automation", "=", "auto"), ("state", "=", "open")])
        for agreement in agreements:
            # contractele scadente azi si cele restante (ex. cron-ul nu a rulat in ziua scadentei);
            # dublarea in aceeasi perioada e evitata in make_billing_automation (consum existent)
            if not agreement.next_date_invoice or agreement.next_date_invoice > fields.Date.context_today(self):
                agreements = agreements - agreement
        return agreements

    @api.model
    def _get_auto_billing_period(self):
        """Perioada de serviciu a lunii curente, unică; altfel None (cu avertisment în log)."""
        from_date = fields.Date.context_today(self) + relativedelta(day=1, months=0, days=0)
        to_date = fields.Date.context_today(self) + relativedelta(day=1, months=1, days=-1)
        domain = [("date_start", "=", from_date), ("date_end", "=", to_date)]
        service_period = self.env["service.date.range"].search(domain)
        if len(service_period) != 1:
            _logger.warning(
                "Billing automation skipped: %s service periods found from %s to %s (exactly one is required).",
                len(service_period),
                from_date,
                to_date,
            )
            return None
        return service_period

    @api.model
    def _get_auto_billing_journal(self, agreement):
        journal = agreement.type_id.journal_id
        if not journal or journal.company_id != agreement.company_id:
            journal = self.env["account.journal"].search(
                [("type", "=", "sale"), ("company_id", "=", agreement.company_id.id)], limit=1
            )
        return journal

    def _get_agreements_waiting_invoice(self):
        """Contractele a caror scadenta are deja un consum nefacturat sau o factura inca in ciorna.

        Data urmatoarei facturi avanseaza abia la postare: pana atunci aceeasi scadenta s-ar
        factura din nou in fiecare luna. Nu opresc contractul, fiindca data nu mai avanseaza din ele:
        consumurile fara factura necesara (cantitate gratuita), notele de credit si facturile postate;
        nici facturile in ciorna mai vechi decat ultima factura postata (uitate, alta scadenta).
        """
        if not self:
            return self
        consumptions = self.env["service.consumption"].search([("agreement_id", "in", self.ids)])
        not_invoiced = consumptions.filtered(
            lambda c: (
                c.state == "draft"
                and not c.invoice_id
                and c.date_invoice
                and c.date_invoice >= c.agreement_id.next_date_invoice
            )
        )
        # data consumului poate fi mutata inaintea scadentei, deci se compara cu ultima factura;
        # ultima factura readusa in ciorna a avansat deja data urmatoarei facturi
        in_draft = consumptions.filtered(
            lambda c: (
                c.invoice_id.state == "draft"
                and c.invoice_id.move_type == "out_invoice"
                and c.invoice_id != c.agreement_id.last_invoice_id
                and (
                    not c.date_invoice
                    or not c.agreement_id.last_date_invoice
                    or c.date_invoice > c.agreement_id.last_date_invoice
                )
            )
        )
        waiting = (not_invoiced | in_draft).agreement_id
        if waiting:
            _logger.warning(
                "Billing automation: agreements %s skipped, their due date already has consumptions without "
                "invoice %s or draft invoices %s.",
                waiting.mapped("name"),
                not_invoiced.ids,
                in_draft.invoice_id.ids,
            )
        return waiting

    @api.model
    def make_billing_automation(self):
        agreements = self.get_agreements_auto_billing()
        if not agreements:
            return
        service_period = self._get_auto_billing_period()
        if not service_period:
            return
        domain = [
            ("service_period_id", "=", service_period.id),
            ("agreement_id", "in", agreements.ids),
        ]
        consumptions = self.env["service.consumption"].search(domain)
        # contractele care au deja consum in perioada curenta nu se mai pregatesc
        agreements -= consumptions.agreement_id
        agreements -= agreements._get_agreements_waiting_invoice()

        # pregatirea si facturarea se fac explicit pe companie si pe jurnal: cron-ul
        # ruleaza ca superuser, iar valorile implicite ale wizard-urilor (perioada,
        # compania utilizatorului, jurnalul ultimului consum) nu sunt un contract stabil
        for company in agreements.company_id:
            company_agreements = agreements.filtered(lambda a, c=company: a.company_id == c)
            # fara jurnal nu se pregatesc consumurile: contractul ar iesi din selectie
            # (consum deja in perioada) si nu ar mai fi reluat de automatizare
            no_journal = company_agreements.filtered(lambda a: not self._get_auto_billing_journal(a))
            if no_journal:
                _logger.warning(
                    "Billing automation: no sale journal for company %s, agreements %s skipped.",
                    company.name,
                    no_journal.mapped("name"),
                )
                company_agreements -= no_journal
            if not company_agreements:
                continue
            preparation = (
                self.env["service.billing.preparation"]
                .with_company(company)
                .create(
                    {
                        "service_period_id": service_period.id,
                        "company_id": company.id,
                        "agreement_ids": [(6, 0, company_agreements.ids)],
                    }
                )
            )
            new_consumptions = preparation._prepare_consumptions()
            # o corectie fara factura initiala nu se factureaza: contractul ei se sare
            # (ramane in ciorna), celelalte contracte se factureaza
            missing = self.env["service.billing"]._get_corrections_without_invoice(new_consumptions)
            if missing:
                _logger.warning(
                    "Billing automation: agreements %s skipped, corrections %s have no original invoice.",
                    missing.agreement_id.mapped("name"),
                    missing.ids,
                )
                new_consumptions = new_consumptions.filtered(lambda c, a=missing.agreement_id: c.agreement_id not in a)
            by_journal = {}
            for consumption in new_consumptions:
                journal = self._get_auto_billing_journal(consumption.agreement_id)
                by_journal.setdefault(journal, self.env["service.consumption"])
                by_journal[journal] |= consumption
            for journal, journal_consumptions in by_journal.items():
                if not journal:
                    _logger.warning(
                        "Billing automation: no sale journal for company %s, consumptions %s not invoiced.",
                        company.name,
                        journal_consumptions.ids,
                    )
                    continue
                billing = (
                    self.env["service.billing"]
                    .with_company(company)
                    .with_context(auto=True)
                    .create(
                        {
                            "company_id": company.id,
                            "journal_id": journal.id,
                            "consumption_ids": [(6, 0, journal_consumptions.ids)],
                        }
                    )
                )
                try:
                    with self.env.cr.savepoint():
                        billing.do_billing()
                except UserError as error:
                    # ex. numai consumuri sub cantitatea gratuita: nu blocam celelalte companii
                    _logger.warning(
                        "Billing automation: consumptions %s not invoiced: %s", journal_consumptions.ids, error
                    )

    def action_service_billing_preparation(self):
        action = self.env["ir.actions.actions"]._for_xml_id(
            "deltatech_service_agreement.action_service_billing_preparation"
        )
        action["context"] = {
            "default_company_id": self.env.company.id,
            "default_agreement_ids": [(6, 0, self.ids)],
        }
        return action

    def lock_agreement(self):
        return self.write({"is_locked": True})

    def unlock_agreement(self):
        return self.write({"is_locked": False})


class ServiceAgreementType(models.Model):
    _name = "service.agreement.type"
    _description = "Service Agreement Type"
    name = fields.Char(string="Type", translate=True)
    journal_id = fields.Many2one("account.journal", "Journal", required=True)


class ServiceAgreementGroup(models.Model):
    _name = "service.agreement.group"
    _description = "Service Group"
    name = fields.Char(string="Service Group")


class ServiceAgreementLine(models.Model):
    _name = "service.agreement.line"
    _description = "Service Agreement Line"
    _order = "sequence,id desc,agreement_id"

    sequence = fields.Integer(
        string="Sequence",
        default=-1,
        help="Gives the sequence of this line when displaying the agreement.",
    )
    agreement_id = fields.Many2one("service.agreement", string="Contract Services", ondelete="cascade")
    product_id = fields.Many2one(
        "product.product",
        string="Service",
        ondelete="set null",
        domain=[("type", "=", "service")],
        required=False,
    )
    quantity = fields.Float(string="Quantity", digits="Product Unit of Measure")
    quantity_free = fields.Float(string="Quantity Free", digits="Product Unit of Measure")
    uom_id = fields.Many2one("uom.uom", string="Unit of Measure", ondelete="set null")
    price_unit = fields.Float(string="Unit Price", required=True, digits="Service Price", default=1)
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        required=True,
        domain=[("name", "in", ["RON", "EUR"])],
    )

    active = fields.Boolean(default=True)  # pentru a ascunde liniile din contract care nu
    invoice_description = fields.Char(string="Invoice Description")

    company_id = fields.Many2one(
        "res.company",
        string="Company",
        related="agreement_id.company_id",
        store=True,
        readonly=True,
        related_sudo=False,
    )
    has_free_cycles = fields.Boolean("Has free cycles")
    cycles_free = fields.Integer(string="Free cycles", help="Free invoice cycles remaining")

    analytic_account_id = fields.Many2one("account.analytic.account", string="Analytic", ondelete="restrict")

    @api.model_create_multi
    def create(self, vals_list):
        # linia face parte din contract: cine o adauga trebuie sa poata modifica contractul
        agreement_ids = {vals["agreement_id"] for vals in vals_list if vals.get("agreement_id")}
        self.env["service.agreement"].browse(agreement_ids).check_access("write")
        return super().create(vals_list)

    def write(self, vals):
        if vals.get("agreement_id"):
            # mutarea liniei pe alt contract: verificam accesul si pe contractul nou
            self.env["service.agreement"].browse(vals["agreement_id"]).check_access("write")
        return super().write(vals)

    @api.model
    def get_value_for_consumption(self):
        # calcul pret unitar din pretul produsului daca in contract este 0
        if self.price_unit == 0.0:
            product_price_currency = self.product_id.currency_id
            product_price = self.product_id.lst_price
            date = fields.Date.context_today(self)
            # fara rotunjire la moneda: pretul consumului pastreaza zecimalele "Service Price"
            price_unit = product_price_currency._convert(
                product_price, self.currency_id, self.env.company, date, round=False
            )
        else:
            price_unit = self.price_unit
        quantity = self.quantity
        if self.has_free_cycles and self.cycles_free > 0:  # if there are free cycles available
            quantity = 0
        cons_value = {
            "product_id": self.product_id.id,
            "quantity": quantity,
            "price_unit": price_unit,
            "currency_id": self.currency_id.id,
        }
        return cons_value

    @api.model
    def after_create_consumption(self, consumption):
        pass

    def do_billing_preparation(self, service_period_id):
        consumptions = self.env["service.consumption"]
        for line in self:
            agreement = line.agreement_id
            cons_value = line.get_value_for_consumption()
            if cons_value:
                from_uninstall = False
                if self.env.context.get("from_uninstall"):
                    from_uninstall = True
                cons_value.update(
                    {
                        "partner_id": agreement.partner_id.id,
                        "service_period_id": service_period_id.id,
                        "agreement_id": agreement.id,
                        "agreement_line_id": line.id,
                        "date_invoice": agreement.next_date_invoice,
                        "group_id": agreement.group_id.id,
                        "analytic_account_id": line.analytic_account_id.id,
                        "state": "draft",
                        "from_uninstall": from_uninstall,
                    }
                )
                consumption = self.env["service.consumption"].create(cons_value)
                if consumption:
                    if line.has_free_cycles and line.cycles_free > 0:
                        new_cycles = line.cycles_free - 1
                        line.write({"cycles_free": new_cycles})  # decrementing free cycle
                        consumption.update(
                            {"with_free_cycle": True}
                        )  # noting that was created with free cycle - used to increment it back on delete
                line.after_create_consumption(consumption)
                consumptions |= consumption

        return consumptions
