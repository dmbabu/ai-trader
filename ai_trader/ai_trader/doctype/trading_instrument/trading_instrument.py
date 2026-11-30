import frappe
from frappe.model.document import Document


class TradingInstrument(Document):
    def validate(self):
        self.instrument_key = (self.instrument_key or "").strip().upper()
        if self.instrument_type == "Forex":
            self.pair = (self.pair or "").replace(".", "").replace("/", "").strip().upper()
            if len(self.pair) != 6:
                frappe.throw("Currency pair must be 6 letters, e.g. EURUSD.")
            if "USD" not in (self.pair[:3], self.pair[3:]):
                frappe.throw("Only pairs that include USD are supported for now.")
            self.exchange = self.exchange or "IDEALPRO"
            self.multiplier = 1
        else:
            self.symbol = (self.symbol or "").strip().upper()
            if (self.currency or "USD") != "USD":
                frappe.throw("Only USD-denominated instruments are supported for now.")
        if self.instrument_type == "Stock":
            self.exchange = self.exchange or "SMART"
            self.multiplier = 1
        if (self.multiplier or 0) <= 0:
            frappe.throw("Multiplier must be positive.")
