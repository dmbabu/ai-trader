import frappe
from frappe.model.document import Document

from ai_trader.engine.settings import SafetyError, Settings, check_mode


class TradingSettings(Document):
    def validate(self):
        settings = Settings(host=self.ib_host, port=int(self.ib_port or 0),
                            client_id=int(self.client_id or 0), mode=(self.trading_mode or "").lower())
        try:
            check_mode(settings, self.live_confirmation or "")
        except SafetyError as e:
            frappe.throw(str(e), title="Safety check")
        if self.trading_mode == "Paper":
            self.live_confirmation = None
        if (self.pacing_seconds or 0) < 2:
            frappe.throw("Keep at least 2 seconds between historical requests to respect IBKR pacing.")
