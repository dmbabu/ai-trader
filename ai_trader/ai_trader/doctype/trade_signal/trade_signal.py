import frappe
from frappe.model.document import Document
from frappe.utils import now_datetime

from ai_trader.engine.risk import RiskGate, TradeProposal
from ai_trader.trading import account_state, get_instruments, get_limits, halt_trading

GATED_STATUSES = ("Proposed", "Approved")


class TradeSignal(Document):
    def validate(self):
        if self.status not in GATED_STATUSES:
            return
        if self.strategy and self.status == "Approved":
            if frappe.db.get_value("Trading Strategy", self.strategy, "status") != "Approved":
                frappe.throw(f"Strategy {self.strategy} is not Approved, so its signals cannot be approved.")
        self.run_risk_gate()
        if self.status == "Approved":
            if self.risk_check != "Passed":
                frappe.throw(f"Risk gate rejected this signal: {self.risk_notes}", title="Risk gate")
            before = self.get_doc_before_save()
            if not before or before.status != "Approved":
                self.approved_by = frappe.session.user
                self.approved_on = now_datetime()

    def run_risk_gate(self):
        instruments = get_instruments()
        gate = RiskGate(get_limits(), instruments)
        acct = account_state(instruments, exclude_signal=self.name)
        proposal = TradeProposal(
            key=self.instrument, direction=(self.direction or "").lower(),
            entry=self.entry_price, stop=self.stop_loss, target=self.take_profit, reason=self.reason or "",
        )
        try:
            d = gate.evaluate(proposal, acct)
        except ValueError as e:
            frappe.throw(str(e), title="Risk gate")
        if d.halt:
            halt_trading("; ".join(d.reasons))
        self.risk_check = "Passed" if d.approved else "Failed"
        self.quantity = d.quantity
        self.risk_usd = d.risk_usd
        self.reward_risk = d.reward_risk
        self.equity_used = acct.equity
        self.risk_notes = "\n".join(d.reasons)

    @frappe.whitelist()
    def approve(self):
        self.status = "Approved"
        self.save()

    @frappe.whitelist()
    def reject(self):
        self.status = "Rejected"
        self.save()


def expire_stale_signals():
    for name in frappe.get_all("Trade Signal",
                               filters={"status": "Proposed", "valid_until": ["<", now_datetime()]},
                               pluck="name"):
        frappe.db.set_value("Trade Signal", name, "status", "Expired")
