from lxml import etree

from odoo.tests import TransactionCase, tagged
from odoo.tools.safe_eval import safe_eval


@tagged("post_install", "-at_install")
class TestBuildingAgreement(TransactionCase):
    def test_agreement_domain_follows_tenant_and_state(self):
        view = self.env["property.building"].get_view(view_type="form")
        node = etree.fromstring(view["arch"]).find(".//field[@name='agreement_id']")
        tenant, other = self.env["res.partner"].create([{"name": "Tenant"}, {"name": "Other tenant"}])
        cycle = self.env["service.cycle"].create({"name": "Monthly", "unit": "month", "value": 1})
        agreements = self.env["service.agreement"].create(
            [
                {"name": "BA-open", "partner_id": tenant.id, "state": "open", "cycle_id": cycle.id},
                {"name": "BA-draft", "partner_id": tenant.id, "state": "draft", "cycle_id": cycle.id},
                {"name": "BA-other", "partner_id": other.id, "state": "open", "cycle_id": cycle.id},
            ]
        )

        def search(tenant_id):
            leaves = safe_eval(node.get("domain"), {"tenant_id": tenant_id})
            return self.env["service.agreement"].search(leaves + [("id", "in", agreements.ids)])

        self.assertEqual(search(tenant.id), agreements[0])
        self.assertEqual(search(False), agreements[0] + agreements[2])
