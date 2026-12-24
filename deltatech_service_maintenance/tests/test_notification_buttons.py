# ©  2026 Deltatech
# See README.rst file on addons root folder for license details

from lxml import etree

from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tools.safe_eval import safe_eval

from .common import TestServiceBase


@tagged("post_install", "-at_install")
class TestServiceNotificationButtons(TestServiceBase):
    """The header buttons offered by the form must be accepted by the server in that state."""

    def _notification_in_state(self, state):
        notification = self.env["service.notification"].create(
            {
                "partner_id": self.partner.id,
                "service_location_id": self.location.id,
                "user_id": self.env.user.id,
            }
        )
        if state != "new":
            notification.action_assign()
        if state in ("progress", "done"):
            notification.action_start()
        if state == "done":
            notification.action_done()
        self.assertEqual(notification.state, state)
        return notification

    def _is_visible(self, button_name, notification):
        view = self.env.ref("deltatech_service_maintenance.view_service_notification_form")
        arch = etree.fromstring(self.env["service.notification"].get_view(view.id, "form")["arch"])
        button = arch.xpath(f"//header/button[@name='{button_name}']")[0]
        values = {
            "state": notification.state,
            "category": notification.category,
            "order_id": notification.order_id.id,
            "piking_id": notification.piking_id.id,
        }
        return not safe_eval(button.get("invisible", "False"), values)

    def _assert_visible_only_when_accepted(self, button_name):
        for state in ("new", "assigned", "progress", "done"):
            with self.subTest(button=button_name, state=state):
                notification = self._notification_in_state(state)
                visible = self._is_visible(button_name, notification)
                try:
                    getattr(notification, button_name)()
                    accepted = True
                except UserError:
                    accepted = False
                self.assertEqual(visible, accepted)

    def test_assign(self):
        self._assert_visible_only_when_accepted("action_assign")

    def test_taking(self):
        self._assert_visible_only_when_accepted("action_taking")

    def test_cancel_assign(self):
        self._assert_visible_only_when_accepted("action_cancel_assign")

    def test_cancel_assign_returns_to_new(self):
        notification = self._notification_in_state("assigned")
        notification.action_cancel_assign()
        self.assertEqual(notification.state, "new")

    def test_visible_buttons_do_not_fail(self):
        """Buttons without a state check on the server: whatever is shown must run."""
        buttons = ("action_start", "action_order", "action_done", "new_transfer_button", "new_sale_order_button")
        for state in ("new", "assigned", "progress", "done"):
            for category in ("defect_finding", "transfer"):
                for button_name in buttons:
                    with self.subTest(button=button_name, state=state, category=category):
                        notification = self._notification_in_state(state)
                        notification.category = category
                        if self._is_visible(button_name, notification):
                            getattr(notification, button_name)()
