app_name = "ai_trader"
app_title = "AI Trader"
app_publisher = "Keith"
app_description = "AI-assisted trading on Interactive Brokers, paper first"
app_email = "noreply@example.com"
app_license = "proprietary"

# Desk navigation (Frappe 16.50+): a tile on the Apps screen, a dock entry and the
# module sidebar. desktop_icon/ and workspace_sidebar/ stay for sites before 16.50.
add_to_apps_screen = [
	{
		"name": "ai_trader",
		"logo": "/assets/ai_trader/icons/ai_trader.svg",
		"title": "AI Trader",
		"route": "/desk/ai-trader",
		"has_permission": "ai_trader.desk_navigation.has_app_permission",
		"sequence_id": 30,
	}
]

# The module home block ships as a fixture; the workspace references it by name.
fixtures = [
	{"dt": "Custom HTML Block", "filters": [["name", "in", ["AI Trader Overview"]]]},
]

after_install = "ai_trader.install.after_install"

# Expire stale signals every hour
scheduler_events = {
    "hourly": ["ai_trader.ai_trader.doctype.trade_signal.trade_signal.expire_stale_signals"],
}
