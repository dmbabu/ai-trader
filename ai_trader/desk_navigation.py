"""This app's place in Frappe's v16 desk navigation: its tile on the Apps screen.

The dock and the sidebar ship as files (`dock/`, `ai_trader/sidebar/`) and need no
code. Only the tile's gate does, because `add_to_apps_screen` names a function.
Same gate as the seal_* apps (SEAL_DEV_RULES §1.4), with no cross-app import.
"""

import frappe

APP = "ai_trader"


def has_app_permission() -> bool:
	"""Whether the session user gets this app's tile on the Apps screen.

	**Never raises.** `frappe.boot.load_desktop_data` calls this inside session
	boot, so an exception here is not a missing tile but a desk that fails to
	load for every user. Frappe shows a tile for an app with no gate at all, so
	that is the answer when the gate cannot work one out.
	"""
	try:
		return _tile_is_reachable()
	except Exception:
		frappe.logger("desk").warning(f"{APP}: app tile gate failed, showing the tile", exc_info=True)
		return True


def _tile_is_reachable() -> bool:
	"""Shown to any desk user who can read at least one document in one of the
	app's modules they have not blocked. Website users never get a tile.

	Called once per boot, so it stays to one query.
	"""
	from frappe.permissions import get_doctypes_with_read

	user = frappe.session.user
	if user == "Administrator":
		return True
	if frappe.get_cached_value("User", user, "user_type") != "System User":
		return False

	# Read blocked modules from the User: frappe.utils.modules changed between 16.29 and 16.50.
	blocked = set(frappe.get_cached_doc("User", user).get_blocked_modules() or [])
	modules = [m for m in frappe.get_module_list(APP) if m not in blocked]
	readable = get_doctypes_with_read()
	if not modules or not readable:
		return False

	return bool(
		frappe.get_all(
			"DocType",
			filters={"module": ["in", modules], "istable": 0, "name": ["in", readable]},
			limit=1,
		)
	)
