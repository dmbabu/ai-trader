import json

import frappe
from frappe.model.document import Document
from frappe.utils import now_datetime


class TradingStrategy(Document):
    def validate(self):
        try:
            params = json.loads(self.parameters or "{}")
        except ValueError:
            frappe.throw("Parameters must be valid JSON.")
        if not isinstance(params, dict):
            frappe.throw("Parameters must be a JSON object.")
        if len(params) > 4:
            frappe.msgprint("More than 4 tunable parameters makes overfitting likely.", indicator="orange")

        before = self.get_doc_before_save()
        if self.status == "Approved" and (not before or before.status != "Approved"):
            if not self.bt_trades:
                frappe.throw("Run a backtest before approving this strategy.")
            self.approved_by = frappe.session.user
            self.approved_on = now_datetime()
