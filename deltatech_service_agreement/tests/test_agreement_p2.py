# ©  2026 Deltatech
# See README.rst file on addons root folder for license details

from unittest.mock import patch

from dateutil.relativedelta import relativedelta
from freezegun import freeze_time

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import Form, new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

from .test_agreement_billing_p1 import AgreementBillingCommon


class AgreementP2Common(AgreementBillingCommon):
    def _consumption(self, agreement, quantity, price_unit=None, line=None):
        line = line or agreement.agreement_line[:1]
        return self.env["service.consumption"].create(
            {
                "partner_id": agreement.partner_id.id,
                "service_period_id": self.period.id,
                "agreement_id": agreement.id,
                "agreement_line_id": line.id,
                "product_id": line.product_id.id,
                "quantity": quantity,
                "price_unit": line.price_unit if price_unit is None else price_unit,
                "currency_id": line.currency_id.id,
                "date_invoice": self.today,
            }
        )


@tagged("post_install", "-at_install")
class TestAgreementConsumptionFlows(AgreementP2Common):
    """AGREEMENT-012/014/008."""

    def test_distribution_reference_on_consumption_without_name(self):
        """AGREEMENT-012: referinta noua se aplica si unui consum fara referinta."""
        agreement = self._create_agreement("DIST-3", price=10.0)
        consumption = self._consumption(agreement, 1, price_unit=10.0)
        self.assertFalse(consumption.name)
        wizard = (
            self.env["service.distribution"]
            .with_context(active_ids=consumption.ids)
            .create(
                {
                    "product_id": self.service_product.id,
                    "quantity": 1,
                    "amount": 5.0,
                    "type": "val",
                    "add_values": True,
                    "reference": "REF-NEW",
                }
            )
        )
        wizard.do_distribution()
        self.assertEqual(consumption.name, "REF-NEW")
        self.assertEqual(consumption.price_unit, 15.0)

    def test_native_cancel_releases_consumptions(self):
        """AGREEMENT-014: butonul nativ de anulare (button_cancel) elibereaza consumurile."""
        agreement = self._create_agreement("CANC-1", price=10.0)
        consumption = self._consumption(agreement, 1, price_unit=10.0)
        wizard = (
            self.env["service.billing"]
            .with_context(active_ids=consumption.ids)
            .create({"company_id": self.env.company.id, "journal_id": self.journal.id})
        )
        move = self.env["account.move"].search(wizard.do_billing()["domain"])
        self.assertEqual(consumption.state, "done")
        move.action_post()
        self.assertEqual(agreement.total_invoiced, 10.0)
        move.button_cancel()
        self.assertEqual(move.state, "cancel")
        self.assertEqual(consumption.state, "draft")
        self.assertFalse(consumption.invoice_id)
        self.assertEqual(agreement.total_invoiced, 0.0)

    def test_native_cancel_restores_billing_schedule(self):
        """AGREEMENT-014: factura anulata nu mai e "ultima factura" a contractului."""
        agreement = self._create_agreement("CANC-2", price=10.0)
        moves = self.env["account.move"]
        previous = self.env["service.date.range"].create(
            {
                "name": "CANC previous",
                "date_start": self.period.date_start + relativedelta(months=-1),
                "date_end": self.period.date_start + relativedelta(days=-1),
            }
        )
        for months, period in ((1, previous), (0, self.period)):
            consumption = self._consumption(agreement, 1, price_unit=10.0)
            consumption.service_period_id = period
            wizard = (
                self.env["service.billing"]
                .with_context(active_ids=consumption.ids)
                .create({"company_id": self.env.company.id, "journal_id": self.journal.id})
            )
            move = self.env["account.move"].search(wizard.do_billing()["domain"])
            move.invoice_date = self.today - relativedelta(months=months)
            move.action_post()
            moves += move
        first, second = moves
        self.assertEqual(agreement.last_invoice_id, second)

        second.button_cancel()
        self.assertEqual(agreement.last_invoice_id, first)
        self.assertEqual(agreement.last_date_invoice, first.invoice_date)

        first.button_cancel()
        self.assertFalse(agreement.last_invoice_id)
        self.assertFalse(agreement.last_date_invoice)

    def _bill_and_post(self, consumption):
        wizard = (
            self.env["service.billing"]
            .with_context(active_ids=consumption.ids)
            .create({"company_id": self.env.company.id, "journal_id": self.journal.id})
        )
        move = self.env["account.move"].search(wizard.do_billing()["domain"])
        move.action_post()
        return move

    def test_reopened_invoice_takes_its_consumptions_back(self):
        """Factura anulata si redeschisa isi reia consumurile: nu mai pot fi facturate a doua oara."""
        agreement = self._create_agreement("REOP-1", price=10.0)
        consumption = self._consumption(agreement, 1, price_unit=10.0)
        move = self._bill_and_post(consumption)
        move.button_cancel()
        move.button_draft()
        self.assertEqual(consumption.state, "done")
        self.assertEqual(consumption.invoice_id, move)
        move.action_post()
        self.assertEqual(agreement.total_invoiced, 10.0)

    def test_canceled_invoice_billed_again_cannot_be_reopened(self):
        """Daca intre timp consumurile au alta factura, cea anulata nu se mai redeschide."""
        agreement = self._create_agreement("REOP-2", price=10.0)
        consumption = self._consumption(agreement, 1, price_unit=10.0)
        move = self._bill_and_post(consumption)
        move.button_cancel()
        new_move = self._bill_and_post(consumption)
        with self.assertRaises(UserError):
            move.button_draft()
        self.assertEqual(consumption.invoice_id, new_move)
        # factura curenta se redeschide normal
        new_move.button_draft()
        self.assertEqual(consumption.invoice_id, new_move)

    def test_canceled_invoice_with_deleted_consumption_cannot_be_reopened(self):
        """Consumul eliberat si sters se pregateste din nou: factura veche nu mai poate reveni langa cea noua."""
        agreement = self._create_agreement("REOP-3", price=10.0)
        consumption = self._consumption(agreement, 1, price_unit=10.0)
        move = self._bill_and_post(consumption)
        move.button_cancel()
        consumption.unlink()
        # nici inainte de noua facturare: perioada ar putea fi pregatita si facturata dupa redeschidere
        with self.assertRaisesRegex(UserError, "Prepare the billing"):
            move.button_draft()
        new_move = self._bill_and_post(self._consumption(agreement, 1, price_unit=10.0))
        with self.assertRaisesRegex(UserError, "Prepare the billing"):
            move.button_draft()
        self.assertEqual(move.state, "cancel")
        self.assertEqual(new_move.state, "posted")
        self.assertEqual(agreement.total_invoiced, 10.0)

    def test_two_canceled_invoices_of_a_consumption_are_not_reopened_together(self):
        """Doua facturi anulate ale aceluiasi consum nu se redeschid in aceeasi operatie."""
        agreement = self._create_agreement("REOP-4", price=10.0)
        consumption = self._consumption(agreement, 1, price_unit=10.0)
        first = self._bill_and_post(consumption)
        first.button_cancel()
        second = self._bill_and_post(consumption)
        second.button_cancel()
        with self.assertRaises(UserError):
            (first + second).button_draft()
        second.button_draft()
        self.assertEqual(consumption.invoice_id, second)

    def test_total_invoiced_subtracts_credit_note(self):
        """AGREEMENT-013: nota de credit de stornare scade din total (valoarea inregistrata, cu semn)."""
        agreement = self._create_agreement("CN-1", price=10.0)
        consumption = self._consumption(agreement, 2, price_unit=10.0)
        wizard = (
            self.env["service.billing"]
            .with_context(active_ids=consumption.ids)
            .create({"company_id": self.env.company.id, "journal_id": self.journal.id})
        )
        move = self.env["account.move"].search(wizard.do_billing()["domain"])
        move.action_post()
        self.assertEqual(agreement.total_invoiced, 20.0)
        reversal = (
            self.env["account.move.reversal"]
            .with_context(active_model="account.move", active_ids=move.ids)
            .create({"journal_id": move.journal_id.id})
        )
        credit_note = self.env["account.move"].browse(reversal.refund_moves()["res_id"])
        credit_note.action_post()
        self.assertEqual(agreement.total_invoiced, 0.0)

    def test_cron_without_journal_does_not_prepare_consumptions(self):
        """AGREEMENT-008: fara jurnal nu se creeaza consumuri; dupa configurare cron-ul reia contractul."""
        agreement = self._create_agreement("NOJ-1", automation="auto")
        agreement.next_date_invoice = self.today
        agreement.type_id.journal_id = False
        self.env["account.journal"].search([("type", "=", "sale"), ("company_id", "=", agreement.company_id.id)]).write(
            {"active": False}
        )
        self.env["service.agreement"].make_billing_automation()
        self.assertFalse(self.env["service.consumption"].search([("agreement_id", "=", agreement.id)]))
        agreement.type_id.journal_id = self.journal
        self.journal.active = True
        self.env["service.agreement"].make_billing_automation()
        consumption = self.env["service.consumption"].search([("agreement_id", "=", agreement.id)])
        self.assertEqual(len(consumption), 1)
        self.assertTrue(consumption.invoice_id)


@tagged("post_install", "-at_install")
class TestAgreementGroupedUom(AgreementP2Common):
    """AGREEMENT-002: gruparea pe serviciu nu aduna cantitati in unitati de masura diferite."""

    def test_group_service_keeps_lines_with_different_uom_separate(self):
        agreement = self._create_agreement("UOM-1", price=10.0)
        line_unit = agreement.agreement_line
        line_dozen = line_unit.copy({"agreement_id": agreement.id, "uom_id": self.env.ref("uom.product_uom_dozen").id})
        consumptions = self._consumption(agreement, 1, line=line_unit) | self._consumption(
            agreement, 1, line=line_dozen
        )
        wizard = (
            self.env["service.billing"]
            .with_context(active_ids=consumptions.ids)
            .create({"company_id": self.env.company.id, "journal_id": self.journal.id, "group_service": True})
        )
        move = self.env["account.move"].search(wizard.do_billing()["domain"])
        self.assertEqual(len(move.invoice_line_ids), 2)
        self.assertEqual(
            {(line.product_uom_id, line.agreement_line_id, line.quantity) for line in move.invoice_line_ids},
            {(line_unit.uom_id, line_unit, 1.0), (line_dozen.uom_id, line_dozen, 1.0)},
        )

    def test_group_service_still_merges_same_uom(self):
        agreement = self._create_agreement("UOM-2", price=10.0)
        line_unit = agreement.agreement_line
        line_other = line_unit.copy({"agreement_id": agreement.id})
        consumptions = self._consumption(agreement, 1, line=line_unit) | self._consumption(
            agreement, 2, line=line_other
        )
        wizard = (
            self.env["service.billing"]
            .with_context(active_ids=consumptions.ids)
            .create({"company_id": self.env.company.id, "journal_id": self.journal.id, "group_service": True})
        )
        move = self.env["account.move"].search(wizard.do_billing()["domain"])
        self.assertEqual(len(move.invoice_line_ids), 1)
        self.assertEqual(move.invoice_line_ids.quantity, 3.0)


@tagged("post_install", "-at_install")
class TestAgreementNextInvoiceDate(AgreementP2Common):
    """AGREEMENT-003: data urmatoarei facturi urmeaza modificarile de program."""

    def test_schedule_changes_recompute_next_date(self):
        agreement = self._create_agreement("SCHED-1")
        start = fields.Date.to_date("2026-01-10")
        agreement.date_agreement = start
        self.assertEqual(agreement.next_date_invoice, start + relativedelta(months=1))

        weekly = self.env["service.cycle"].create({"name": "Weekly", "value": 1, "unit": "week"})
        agreement.cycle_id = weekly
        self.assertEqual(agreement.next_date_invoice, start + relativedelta(weeks=1))

        weekly.value = 2
        self.assertEqual(agreement.next_date_invoice, start + relativedelta(weeks=2))

        agreement.cycle_id = self.cycle
        agreement.invoice_day = 25
        self.assertEqual(agreement.next_date_invoice, fields.Date.to_date("2026-02-25"))

        agreement.invoice_day = -1
        self.assertEqual(agreement.next_date_invoice, fields.Date.to_date("2026-02-28"))

        agreement.date_agreement = fields.Date.to_date("2026-03-05")
        self.assertEqual(agreement.next_date_invoice, fields.Date.to_date("2026-04-30"))

    def test_invoice_date_change_recomputes_next_date(self):
        agreement = self._create_agreement("SCHED-2")
        consumption = self._consumption(agreement, 1)
        wizard = (
            self.env["service.billing"]
            .with_context(active_ids=consumption.ids)
            .create({"company_id": self.env.company.id, "journal_id": self.journal.id})
        )
        move = self.env["account.move"].search(wizard.do_billing()["domain"])
        move.invoice_date = fields.Date.to_date("2026-05-10")
        move.action_post()
        self.assertEqual(agreement.last_invoice_id, move)
        self.assertEqual(agreement.next_date_invoice, fields.Date.to_date("2026-06-10"))
        move.button_draft()
        move.invoice_date = fields.Date.to_date("2026-05-20")
        self.assertEqual(agreement.last_date_invoice, fields.Date.to_date("2026-05-20"))
        self.assertEqual(agreement.next_date_invoice, fields.Date.to_date("2026-06-20"))


@tagged("post_install", "-at_install")
class TestAgreementOverdueAutoBilling(AgreementP2Common):
    """AGREEMENT-004: contractele restante raman in facturarea automata."""

    def _run_automation_next_month(self, agreement):
        next_month = self.today + relativedelta(months=1, day=1)
        next_month_end = next_month + relativedelta(day=31)
        period_domain = [("date_start", "=", next_month), ("date_end", "=", next_month_end)]
        if not self.env["service.date.range"].search(period_domain):
            self.env["service.date.range"].create(
                {"name": "P2 next month", "date_start": next_month, "date_end": next_month_end}
            )
        with freeze_time(next_month):
            self.assertIn(agreement, self.env["service.agreement"].get_agreements_auto_billing())
            self.assertTrue(self.env["service.agreement"]._get_auto_billing_period())
            self.env["service.agreement"].make_billing_automation()

    def test_overdue_agreement_is_selected(self):
        overdue = self._create_agreement("OVERDUE-1", automation="auto")
        due = self._create_agreement("DUE-1", automation="auto")
        future = self._create_agreement("FUTURE-1", automation="auto")
        overdue.next_date_invoice = self.today - relativedelta(days=1)
        due.next_date_invoice = self.today
        future.next_date_invoice = self.today + relativedelta(days=1)
        selected = self.env["service.agreement"].get_agreements_auto_billing()
        self.assertIn(overdue, selected)
        self.assertIn(due, selected)
        self.assertNotIn(future, selected)

    def test_overdue_agreement_is_billed_once(self):
        overdue = self._create_agreement("OVERDUE-2", automation="auto")
        overdue.next_date_invoice = self.today - relativedelta(days=1)
        self.env["service.agreement"].make_billing_automation()
        self.env["service.agreement"].make_billing_automation()
        consumption = self.env["service.consumption"].search([("agreement_id", "=", overdue.id)])
        self.assertEqual(len(consumption), 1)
        self.assertTrue(consumption.invoice_id)

    def test_unposted_invoice_is_not_billed_again_next_month(self):
        """Cat timp factura scadentei e in ciorna, data urmatoare nu avanseaza: nu se emite alta."""
        agreement = self._create_agreement("OVERDUE-3", automation="auto")
        agreement.date_agreement = self.today - relativedelta(days=1) - self.cycle.get_cycle()
        self.assertLess(agreement.next_date_invoice, self.today + relativedelta(days=1))
        self.env["service.agreement"].make_billing_automation()
        domain = [("agreement_id", "=", agreement.id)]
        consumption = self.env["service.consumption"].search(domain)
        self.assertEqual(consumption.invoice_id.state, "draft")
        with self.assertLogs("odoo.addons.deltatech_service_agreement.models.service_agreement", "WARNING"):
            self._run_automation_next_month(agreement)
        self.assertEqual(self.env["service.consumption"].search(domain), consumption)

    def test_draft_invoice_dated_before_due_date_is_not_billed_again(self):
        """Data consumului mutata inaintea scadentei: factura in ciorna opreste in continuare o a doua factura."""
        agreement = self._create_agreement("OVERDUE-4", automation="auto")
        agreement.date_agreement = self.today - self.cycle.get_cycle()
        due_date = agreement.next_date_invoice
        consumption = self._consumption(agreement, 1)
        self.env["service.change.invoice.date"].with_context(active_ids=consumption.ids).create(
            {"date_invoice": due_date - relativedelta(days=5)}
        ).do_change()
        self.env["service.billing"].with_context(active_ids=consumption.ids).create(
            {"company_id": self.env.company.id, "journal_id": self.journal.id}
        ).do_billing()
        self.assertEqual(consumption.invoice_id.state, "draft")
        self.assertLess(consumption.date_invoice, agreement.next_date_invoice)
        with self.assertLogs("odoo.addons.deltatech_service_agreement.models.service_agreement", "WARNING") as logs:
            self._run_automation_next_month(agreement)
        self.assertEqual(self.env["service.consumption"].search([("agreement_id", "=", agreement.id)]), consumption)
        self.assertIn("OVERDUE-4", "".join(logs.output))

    def test_canceled_invoice_is_not_billed_again_by_automation(self):
        """Dupa anulare scadenta revine: consumul eliberat, apoi factura redeschisa, opresc o a doua factura."""
        agreement = self._create_agreement("OVERDUE-6", automation="auto")
        agreement.date_agreement = self.today - self.cycle.get_cycle()
        due_date = agreement.next_date_invoice
        domain = [("agreement_id", "=", agreement.id)]
        self.env["service.agreement"].make_billing_automation()
        consumption = self.env["service.consumption"].search(domain)
        move = consumption.invoice_id
        move.action_post()
        self.assertGreater(agreement.next_date_invoice, due_date)
        move.button_cancel()
        self.assertEqual(agreement.next_date_invoice, due_date)
        with self.assertLogs("odoo.addons.deltatech_service_agreement.models.service_agreement", "WARNING"):
            self._run_automation_next_month(agreement)
        self.assertEqual(self.env["service.consumption"].search(domain), consumption)
        move.button_draft()
        with self.assertLogs("odoo.addons.deltatech_service_agreement.models.service_agreement", "WARNING"):
            self._run_automation_next_month(agreement)
        self.assertEqual(self.env["service.consumption"].search(domain), consumption)
        move.action_post()
        self.assertEqual(agreement.last_invoice_id, move)
        self.assertGreater(agreement.next_date_invoice, due_date)

    def test_reopened_last_invoice_does_not_block_next_period(self):
        """Ultima factura, postata si redeschisa, a avansat deja scadenta: perioada urmatoare se factureaza."""
        agreement = self._create_agreement("OVERDUE-5", automation="auto")
        consumption = self._consumption(agreement, 1)
        consumption.date_invoice = self.today + relativedelta(day=1) - self.cycle.get_cycle()
        self.env["service.billing"].with_context(active_ids=consumption.ids).create(
            {"company_id": self.env.company.id, "journal_id": self.journal.id}
        ).do_billing()
        move = consumption.invoice_id
        move.action_post()
        move.button_draft()
        self._run_automation_next_month(agreement)
        self.assertEqual(self.env["service.consumption"].search_count([("agreement_id", "=", agreement.id)]), 2)

    def test_old_draft_invoice_does_not_block_next_period(self):
        """O factura uitata in ciorna, mai veche decat ultima factura postata, nu opreste contractul."""
        agreement = self._create_agreement("OVERDUE-7", automation="auto")
        agreement.date_agreement = self.today - self.cycle.get_cycle()
        old_period = self.env["service.date.range"].create(
            {
                "name": "P2 old",
                "date_start": self.period.date_start - relativedelta(months=3),
                "date_end": self.period.date_start - relativedelta(months=2, days=1),
            }
        )
        old = self._consumption(agreement, 1)
        old.write({"service_period_id": old_period.id, "date_invoice": old_period.date_end})
        self.env.flush_all()
        current = self._consumption(agreement, 1)
        current.date_invoice = self.today + relativedelta(day=1) - self.cycle.get_cycle()
        for consumption in (old, current):
            self.env["service.billing"].with_context(active_ids=consumption.ids).create(
                {"company_id": self.env.company.id, "journal_id": self.journal.id}
            ).do_billing()
        current.invoice_id.action_post()
        self.assertEqual(old.invoice_id.state, "draft")
        self._run_automation_next_month(agreement)
        self.assertEqual(self.env["service.consumption"].search_count([("agreement_id", "=", agreement.id)]), 3)

    def test_consumption_within_free_quantity_does_not_block_next_period(self):
        """Consumul sub cantitatea gratuita nu are factura si nu avanseaza scadenta: luna urmatoare se factureaza."""
        agreement = self._create_agreement("OVERDUE-8", quantity=5, quantity_free=10, automation="auto")
        agreement.date_agreement = self.today - self.cycle.get_cycle()
        self.env["service.agreement"].make_billing_automation()
        domain = [("agreement_id", "=", agreement.id)]
        first = self.env["service.consumption"].search(domain)
        self.assertEqual(first.state, "none")
        self.assertFalse(first.invoice_id)
        agreement.agreement_line.quantity = 15
        self._run_automation_next_month(agreement)
        second = self.env["service.consumption"].search(domain) - first
        self.assertEqual(second.state, "done")
        self.assertTrue(second.invoice_id)

    def test_posted_credit_note_does_not_block_next_period(self):
        """Corectia postata ca nota de credit nu avanseaza scadenta: luna urmatoare se factureaza."""
        agreement = self._create_agreement("OVERDUE-9", automation="auto")
        previous = self.env["service.date.range"].create(
            {
                "name": "P2 previous",
                "date_start": self.period.date_start - relativedelta(months=1),
                "date_end": self.period.date_start - relativedelta(days=1),
            }
        )
        original = self._consumption(agreement, 2)
        original.write({"service_period_id": previous.id, "date_invoice": self.today - self.cycle.get_cycle()})
        self.env.flush_all()
        self.env["service.billing"].with_context(active_ids=original.ids).create(
            {"company_id": self.env.company.id, "journal_id": self.journal.id}
        ).do_billing()
        original.invoice_id.action_post()
        correction = self._consumption(agreement, -1)
        correction.date_invoice = agreement.next_date_invoice
        self.env["service.billing"].with_context(active_ids=correction.ids).create(
            {"company_id": self.env.company.id, "journal_id": self.journal.id}
        ).do_billing()
        self.assertEqual(correction.invoice_id.move_type, "out_refund")
        correction.invoice_id.action_post()
        self._run_automation_next_month(agreement)
        self.assertEqual(self.env["service.consumption"].search_count([("agreement_id", "=", agreement.id)]), 3)

    def test_uninvoiced_consumption_of_due_date_is_reported(self):
        """Factura in ciorna stearsa: consumul scadentei asteapta facturarea manuala, cu avertisment in log."""
        agreement = self._create_agreement("OVERDUE-10", automation="auto")
        agreement.date_agreement = self.today - self.cycle.get_cycle()
        self.env["service.agreement"].make_billing_automation()
        domain = [("agreement_id", "=", agreement.id)]
        consumption = self.env["service.consumption"].search(domain)
        consumption.invoice_id.unlink()
        self.assertEqual(consumption.state, "draft")
        with self.assertLogs("odoo.addons.deltatech_service_agreement.models.service_agreement", "WARNING") as logs:
            self._run_automation_next_month(agreement)
        self.assertIn("OVERDUE-10", "".join(logs.output))
        self.assertEqual(self.env["service.consumption"].search(domain), consumption)


@tagged("post_install", "-at_install")
class TestAgreementMassPosting(AgreementP2Common):
    """Postarea care nu trece prin action_post (lista de facturi, asistent, postare automata) avanseaza scadenta."""

    def _draft_invoice(self, agreement, date_invoice=None, quantity=1, period=None):
        consumption = self._consumption(agreement, quantity)
        consumption.write({"date_invoice": date_invoice or self.today, "service_period_id": (period or self.period).id})
        self.env.flush_all()
        self.env["service.billing"].with_context(active_ids=consumption.ids).create(
            {"company_id": self.env.company.id, "journal_id": self.journal.id}
        ).do_billing()
        self.assertEqual(consumption.invoice_id.state, "draft")
        return consumption.invoice_id

    def _previous_period(self):
        return self.env["service.date.range"].create(
            {
                "name": "P2 mass previous",
                "date_start": self.period.date_start - relativedelta(months=1),
                "date_end": self.period.date_start - relativedelta(days=1),
            }
        )

    def _assert_billed(self, agreement, move):
        self.assertEqual(move.state, "posted")
        self.assertEqual(agreement.last_invoice_id, move)
        self.assertEqual(agreement.last_date_invoice, move.invoice_date)
        self.assertEqual(agreement.next_date_invoice, move.invoice_date + self.cycle.get_cycle())

    def _confirm_with_wizard(self, moves):
        self.env["validate.account.move"].create({"move_ids": [(6, 0, moves.ids)]}).validate_move()

    def test_list_posting_updates_every_agreement(self):
        agreements = self._create_agreement("MASS-1", price=10.0) | self._create_agreement("MASS-2", price=20.0)
        moves = self.env["account.move"]
        for agreement in agreements:
            moves |= self._draft_invoice(agreement)
        moves.action_validate_moves_with_confirmation()
        for agreement, move, total in zip(agreements, moves, (10.0, 20.0), strict=True):
            self._assert_billed(agreement, move)
            self.assertEqual(agreement.total_invoiced, total)

    def test_wizard_posting_updates_every_agreement(self):
        agreements = self._create_agreement("MASS-3") | self._create_agreement("MASS-4")
        moves = self.env["account.move"]
        for agreement in agreements:
            moves |= self._draft_invoice(agreement)
        self._confirm_with_wizard(moves)
        for agreement, move in zip(agreements, moves, strict=True):
            self._assert_billed(agreement, move)

    def test_list_posted_invoice_is_not_billed_again(self):
        """Scadenta facturii postate din lista nu se factureaza din nou luna urmatoare."""
        agreement = self._create_agreement("MASS-5", automation="auto")
        agreement.date_agreement = self.today - self.cycle.get_cycle()
        due_date = agreement.next_date_invoice
        self.env["service.agreement"].make_billing_automation()
        move = self.env["service.consumption"].search([("agreement_id", "=", agreement.id)]).invoice_id
        self.assertEqual(move.invoice_date, due_date)
        move.action_validate_moves_with_confirmation()
        self._assert_billed(agreement, move)
        with freeze_time(due_date + self.cycle.get_cycle() - relativedelta(days=1)):
            self.assertNotIn(agreement, self.env["service.agreement"].get_agreements_auto_billing())

    def test_invoices_of_an_agreement_posted_together_keep_the_latest(self):
        """Lista e ordonata descrescator dupa data: ramane cea mai noua factura, nu ultima din selectie."""
        agreement = self._create_agreement("MASS-6")
        older = self._draft_invoice(agreement, self.today - self.cycle.get_cycle(), period=self._previous_period())
        newer = self._draft_invoice(agreement)
        (newer + older).action_validate_moves_with_confirmation()
        self.assertEqual(older.state, "posted")
        self._assert_billed(agreement, newer)

    def test_older_invoice_posted_later_does_not_move_the_date_back(self):
        agreement = self._create_agreement("MASS-7")
        older = self._draft_invoice(agreement, self.today - self.cycle.get_cycle(), period=self._previous_period())
        newer = self._draft_invoice(agreement)
        newer.action_post()
        older.action_post()
        self._assert_billed(agreement, newer)

    def test_deferred_posting_moves_the_date_only_when_posted(self):
        """soft=True lasa factura viitoare in ciorna: scadenta avanseaza abia la postarea reala."""
        future = self._create_agreement("MASS-8")
        current = self._create_agreement("MASS-9")
        next_date = future.next_date_invoice
        future_date = self.today + relativedelta(days=10)
        future_move = self._draft_invoice(future, future_date)
        current_move = self._draft_invoice(current)
        self._confirm_with_wizard(future_move + current_move)
        self._assert_billed(current, current_move)
        self.assertEqual(future_move.state, "draft")
        self.assertFalse(future.last_invoice_id)
        self.assertEqual(future.next_date_invoice, next_date)
        with freeze_time(future_date):
            future_move._post()
        self._assert_billed(future, future_move)

    def test_mass_posted_credit_note_updates_only_the_total(self):
        agreement = self._create_agreement("MASS-10", price=10.0)
        move = self._draft_invoice(agreement, quantity=2)
        move.action_post()
        self.assertEqual(agreement.total_invoiced, 20.0)
        reversal = (
            self.env["account.move.reversal"]
            .with_context(active_model="account.move", active_ids=move.ids)
            .create({"journal_id": move.journal_id.id})
        )
        credit_note = self.env["account.move"].browse(reversal.refund_moves()["res_id"])
        credit_note.action_validate_moves_with_confirmation()
        self.assertEqual(credit_note.state, "posted")
        self._assert_billed(agreement, move)
        self.assertEqual(agreement.total_invoiced, 0.0)

    def test_action_post_updates_the_agreement_once(self):
        agreement = self._create_agreement("MASS-11", price=10.0)
        move = self._draft_invoice(agreement)
        cls = self.env.registry["service.agreement"]
        with patch.object(cls, "compute_totals", autospec=True, side_effect=cls.compute_totals) as compute_totals:
            move.action_post()
        self.assertEqual(compute_totals.call_count, 1)
        self._assert_billed(agreement, move)
        self.assertEqual(agreement.total_invoiced, 10.0)


@tagged("post_install", "-at_install")
class TestAgreementDistribution(AgreementP2Common):
    """AGREEMENT-007: adaugarea unei valori pastreaza valoarea existenta (cantitate x pret)."""

    def _distribute(self, consumptions, amount):
        wizard = (
            self.env["service.distribution"]
            .with_context(active_ids=consumptions.ids)
            .create(
                {
                    "product_id": self.service_product.id,
                    "quantity": 1,
                    "amount": amount,
                    "type": "val",
                    "add_values": True,
                    "reference": False,
                }
            )
        )
        wizard.do_distribution()

    def test_add_amount_keeps_existing_value(self):
        agreement = self._create_agreement("DIST-1", price=10.0)
        consumption = self._consumption(agreement, 3, price_unit=10.0)
        consumption.name = "C"
        self._distribute(consumption, 12.0)
        self.assertEqual(consumption.quantity * consumption.price_unit, 42.0)

    def test_add_amount_zero_quantity(self):
        agreement = self._create_agreement("DIST-2", price=10.0)
        consumption = self._consumption(agreement, 0, price_unit=10.0)
        consumption.name = "C"
        self._distribute(consumption, 12.0)
        self.assertEqual(consumption.quantity * consumption.price_unit, 12.0)


@tagged("post_install", "-at_install")
class TestAgreementActiveCompany(AccountTestInvoicingCommon):
    """AGREEMENT-010 / AGREEMENT-011: wizard-urile folosesc compania activa, nu compania implicita a utilizatorului."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(su=True)
        # 1 USD = 2 EUR
        cls.eur = cls.setup_other_currency("EUR")
        cls.company_a = cls.env.company
        cls.company_b = cls.setup_other_company(name="Service Company B P2", currency_id=cls.eur.id)["company"]
        cls.user = new_test_user(
            cls.env,
            login="service_p2_user",
            groups="base.group_user,account.group_account_invoice,product.group_product_manager,deltatech_service_base.group_service_manager",
            company_id=cls.company_a.id,
            company_ids=[(6, 0, (cls.company_a | cls.company_b).ids)],
        )
        cls.product = cls.env["product.product"].create(
            {"name": "Service P2", "type": "service", "list_price": 100.0, "company_id": cls.company_b.id}
        )
        cls.partner = cls.env["res.partner"].create({"name": "Service customer P2"})
        cls.cycle = cls.env["service.cycle"].create({"name": "Monthly P2", "value": 1, "unit": "month"})
        cls.agreement_b = (
            cls.env["service.agreement"]
            .with_company(cls.company_b)
            .create(
                {
                    "name": "Agreement B P2",
                    "partner_id": cls.partner.id,
                    "company_id": cls.company_b.id,
                    "currency_id": cls.eur.id,
                    "cycle_id": cls.cycle.id,
                }
            )
        )
        cls.agreement_b.contract_open()

    def _env_b(self):
        return self.env(user=self.user, context={"allowed_company_ids": [self.company_b.id, self.company_a.id]})

    def test_price_change_uses_product_company_currency(self):
        env = self._env_b()
        Wizard = env["service.price.change"]
        self.assertEqual(Wizard._default_currency(), self.eur)
        with Form(Wizard) as form:
            form.product_id = self.product.with_env(env)
            self.assertEqual(form.currency_id, self.eur)
            # list_price e in moneda companiei produsului (EUR), fara conversie
            self.assertEqual(form.price_unit, 100.0)

    def test_price_change_writes_list_price_in_product_currency(self):
        env = self._env_b()
        consumption = (
            self.env["service.consumption"]
            .with_company(self.company_b)
            .create(
                {
                    "partner_id": self.partner.id,
                    "service_period_id": self._period().id,
                    "agreement_id": self.agreement_b.id,
                    "product_id": self.product.id,
                    "quantity": 1,
                    "price_unit": 100.0,
                    "currency_id": self.eur.id,
                }
            )
        )
        wizard = (
            env["service.price.change"]
            .with_context(active_ids=consumption.ids)
            .create({"product_id": self.product.id, "price_unit": 150.0, "currency_id": self.eur.id})
        )
        wizard.do_price_change()
        self.assertEqual(consumption.price_unit, 150.0)
        self.assertEqual(self.product.list_price, 150.0)

    def test_billing_preparation_default_uses_active_company(self):
        defaults = self._env_b()["service.billing.preparation"].default_get(["agreement_ids"])
        self.assertEqual(defaults["company_id"], self.company_b.id)
        self.assertIn(self.agreement_b.id, defaults["agreement_ids"][0][2])

    def _period(self):
        today = fields.Date.today()
        date_start = today + relativedelta(day=1)
        date_end = date_start + relativedelta(months=1, days=-1)
        Period = self.env["service.date.range"]
        period = Period.search([("date_start", "=", date_start), ("date_end", "=", date_end)], limit=1)
        return period or Period.create({"name": "P2 period", "date_start": date_start, "date_end": date_end})
