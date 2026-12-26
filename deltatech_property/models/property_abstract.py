# ©  2015-2019 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import api, fields, models


class PropertyProperty(models.AbstractModel):
    _name = "property.property"
    _description = "Property"
    _inherits = {"maintenance.equipment": "base_equipment_id"}

    _inherit = ["mail.thread", "mail.activity.mixin"]
    # Odoo 20: the full access of maintenance.equipment (not only its record rules, as in 19)
    # would restrict land/building, and simple users only read equipment. The rights of land and
    # building are declared in security/ir.access.csv (followers, equipment managers, company);
    # the inherited equipment fields are still written through maintenance.equipment.
    _check_inherits_access = False

    @api.model
    def _default_currency(self):
        return self.env.user.company_id.currency_id

    # def _default_company(self):
    #     return self.env['res.company']._company_default_get(self._name)

    base_equipment_id = fields.Many2one("maintenance.equipment", required=True, ondelete="restrict")

    # exista deja in echipament
    # name = fields.Char(string="Name")

    street = fields.Char()
    street2 = fields.Char()
    zip = fields.Char(change_default=True)
    city = fields.Char()
    state_id = fields.Many2one(
        "res.country.state",
        string="State",
        ondelete="restrict",
        domain="[('country_id', '=', country_id)]",
    )
    country_id = fields.Many2one("res.country", string="Country", ondelete="restrict")

    # exista deja in
    # company_id = fields.Many2one('res.company', 'Company', index=True, default=_default_company)
    # active = fields.Boolean(default=True)

    owner_id = fields.Many2one("res.partner", string="Partner Owner")
    responsible_id = fields.Many2one("res.partner", string="Responsible")
    region_id = fields.Many2one("property.region", string="Region")
    asset_number = fields.Char(string="Asset Number", index=True)

    type_prop = fields.Selection(
        [
            ("patrimony", "Patrimony"),
            ("rent", "Rent"),
            ("loan", "Loan"),
            ("concession", "Concession"),
        ],
        string="Property Type",
    )

    class_number = fields.Char(string="Class")
    class_code = fields.Char(string="Classification code")
    # cost_center_id = fields.Many2one("property.cost.center", string="Cost Center")
    # order_number = fields.Char(string="Order Number")

    acquisition_mode_id = fields.Many2one("property.acquisition", string="Acquisition Mode")
    date_acquisition = fields.Date(string="Acquisition Date")
    doc_acquisition = fields.Char(string="Acquisition Document")

    surface = fields.Float(string="Surface")

    latitude = fields.Float(string="Latitude", digits=(16, 5))
    longitude = fields.Float(string="Longitude", digits=(16, 5))

    # exista in echipament
    # note = fields.Text()

    doc_count = fields.Integer(string="Number of documents", compute="_compute_attached_docs")

    image = fields.Binary(
        "Image",
        attachment=True,
        help="This field holds the image used as image for the property, limited to 1024x1024px.",
    )

    price = fields.Monetary()
    currency_id = fields.Many2one("res.currency", default=_default_currency)
    total_price = fields.Monetary(compute="_compute_total_price")
    property_value_at_purchase = fields.Monetary()
    active = fields.Boolean(default=True)

    def show_map(self):
        url = f"https://www.google.com/maps/search/?api=1&query={self.latitude},{self.longitude}"
        return {
            "type": "ir.actions.act_url",
            "url": url,
            "target": "new",
        }

    def _compute_attached_docs(self):
        for record in self:
            # in a new form the record has a NewId: no attachments yet
            if not record._origin.id:
                record.doc_count = 0
                continue
            domain = [("res_model", "=", self._name), ("res_id", "=", record._origin.id)]
            record.doc_count = self.env["ir.attachment"].search_count(domain)

    @api.depends("price", "surface")
    def _compute_total_price(self):
        for record in self:
            record.total_price = record.price * record.surface

    # The access rules of land and building (security/ir.access.csv) read the followers of the
    # equipment, not the ones of the property.
    # Keep the two lists in step: following a property gives access to it.
    def _message_subscribe(self, partner_ids=None, subtype_ids=None, customer_ids=None):
        res = super()._message_subscribe(partner_ids=partner_ids, subtype_ids=subtype_ids, customer_ids=customer_ids)
        if self and partner_ids:
            self.sudo().base_equipment_id._message_subscribe(partner_ids=partner_ids)
        return res

    def message_unsubscribe(self, partner_ids=None):
        equipment = self.sudo().base_equipment_id
        res = super().message_unsubscribe(partner_ids=partner_ids)
        if partner_ids:
            equipment.message_unsubscribe(partner_ids=partner_ids)
        return res

    def attachment_tree_view(self):
        domain = [("res_model", "=", self._name), ("res_id", "in", self.ids)]
        return {
            "name": self.env._("Documents"),
            "domain": domain,
            "res_model": "ir.attachment",
            "type": "ir.actions.act_window",
            "view_id": False,
            "view_mode": "kanban,list,form",
            "limit": 80,
            "context": {
                "default_res_model": self._name,
                "default_res_id": self.id,
            },
        }

    @api.model
    def default_get(self, fields_list):
        defaults = super().default_get(fields_list)
        if "country_id" in fields_list and not defaults.get("country_id"):
            defaults["country_id"] = self.env.company.partner_id.country_id.id
        return defaults

    @api.onchange("country_id")
    def _onchange_country_id(self):
        # Odoo 19: returning a dynamic domain from an onchange is ignored;
        # the restriction is declared directly on the state_id field.
        # Keep the state consistent with the selected country.
        if self.state_id and self.state_id.country_id != self.country_id:
            self.state_id = False
