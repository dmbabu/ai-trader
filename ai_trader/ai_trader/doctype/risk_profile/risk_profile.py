import frappe
from frappe.model.document import Document

from ai_trader.engine.risk import RiskLimits

RISK_PER_TRADE = {"0.25% of capital": 0.25, "0.5% of capital": 0.5, "1% of capital": 1.0}


class RiskProfile(Document):
    def validate(self):
        try:
            RiskLimits(
                risk_per_trade_pct=self.risk_per_trade_pct,
                max_daily_loss_pct=self.max_daily_loss_pct,
                max_drawdown_pct=self.max_drawdown_pct,
                max_open_positions=self.max_open_positions,
                max_positions_per_asset_class=self.max_positions_per_asset_class,
                max_gross_leverage=self.max_gross_leverage,
                min_reward_risk=self.min_reward_risk,
            )
        except ValueError as e:
            frappe.throw(str(e), title="Limit out of bounds")
        if not self.trading_halted:
            self.halted_reason = None

    @frappe.whitelist()
    def apply_questionnaire(self):
        """Set the hard limits from the questionnaire answers. You can still edit them after."""
        self.risk_per_trade_pct = RISK_PER_TRADE.get(self.loss_per_trade_comfort, 0.5)
        self.max_daily_loss_pct = round(self.risk_per_trade_pct * 4, 2)

        if self.trading_capital and self.max_tolerable_loss:
            tolerable = self.max_tolerable_loss / self.trading_capital * 100
            # Halt well before the loss you said you could absorb.
            self.max_drawdown_pct = max(3, min(20, round(tolerable / 2)))

        if self.losing_streak_reaction == "Stop and reconsider":
            self.min_reward_risk = 1.5   # favours steadier, higher win-rate systems
        elif self.losing_streak_reaction == "Stick to the plan without worry":
            self.min_reward_risk = 2.5   # trend systems: fewer wins, larger winners
        else:
            self.min_reward_risk = 2.0

        self.max_gross_leverage = 1.0 if self.needs_withdrawals else 2.0
        self.max_open_positions = 3 if self.daily_time == "Under 30 minutes" else 5
        self.save()
        return self
