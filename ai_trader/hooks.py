app_name = "ai_trader"
app_title = "AI Trader"
app_publisher = "Keith"
app_description = "AI-assisted trading on Interactive Brokers, paper first"
app_email = "noreply@example.com"
app_license = "proprietary"

after_install = "ai_trader.install.after_install"

# Expire stale signals every hour
scheduler_events = {
    "hourly": ["ai_trader.ai_trader.doctype.trade_signal.trade_signal.expire_stale_signals"],
}
