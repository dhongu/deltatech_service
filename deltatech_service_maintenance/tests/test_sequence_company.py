# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestSequenceOtherCompany(TransactionCase):
    """The document numbering works in every company, not only in the one that installed the module."""

    def test_documents_numbered_in_other_company(self):
        company = self.env["res.company"].create({"name": "Second Service Company"})
        env = self.env(context=dict(self.env.context, allowed_company_ids=company.ids))
        env.user.company_ids |= company
        env = env(user=env.user.id, context=dict(env.context, allowed_company_ids=company.ids))
        self.assertEqual(env.company, company)

        notification = env["service.notification"].create({"subject": "Paper jam"})
        self.assertTrue(notification.name.startswith("NO/"), notification.name)

        order_type = env["service.order.type"].create({"name": "Corrective", "category": "cor"})
        order = env["service.order"].create({"type_id": order_type.id})
        self.assertTrue(order.name.startswith("ORD/"), order.name)

        warranty = env["service.warranty"].create({"type": "recondition"})
        self.assertTrue(warranty.name and warranty.name.startswith("W/"), warranty.name)
