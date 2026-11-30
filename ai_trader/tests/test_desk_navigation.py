"""This app's place in Frappe's v16 navigation: Apps screen tile, dock, module sidebar.

Copied from seal_events' test (SEAL_DEV_RULES §1.4) with `APP` changed. It reads the
files the app ships rather than the site's tables. Run with
`bench --site <site> run-tests --app ai_trader --module ai_trader.tests.test_desk_navigation`.
"""

import json
import pathlib
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

APP = "ai_trader"

LINK_TARGETS = {
	"DocType": "DocType",
	"Report": "Report",
	"Page": "Page",
	"Workspace": "Workspace",
	"Dashboard": "Dashboard",
}


def _package() -> pathlib.Path:
	return pathlib.Path(frappe.get_app_path(APP))


def _shipped_sidebars() -> list[dict]:
	found = []
	for path in _package().glob("*/sidebar/*/*.json"):
		doc = json.loads(path.read_text())
		if doc.get("doctype") == "Sidebar":
			found.append({**doc, "_path": str(path.relative_to(_package()))})
	return found


def _shipped_dock() -> dict | None:
	path = _package() / "dock" / APP / f"{APP}.json"
	return json.loads(path.read_text()) if path.exists() else None


def _required_apps() -> set[str]:
	return {entry.split("/")[-1] for entry in frappe.get_hooks("required_apps", app_name=APP) or []}


def _apps_screen() -> list[dict]:
	return frappe.get_hooks("add_to_apps_screen", app_name=APP) or []


def _desk_user(email: str) -> str:
	user = frappe.new_doc("User")
	user.update({"email": email, "first_name": "Desk", "last_name": "Tester"})
	user.append("roles", {"role": "System Manager"})
	user.insert(ignore_permissions=True, ignore_if_duplicate=True)
	return email


class TestDeskNavigation(IntegrationTestCase):
	def test_app_has_a_way_in(self):
		dock = _shipped_dock()
		self.assertIsNotNone(dock, f"{APP} ships no dock/{APP}/{APP}.json")
		self.assertTrue(_apps_screen() or dock.get("mount_on"),
			f"{APP} has neither an add_to_apps_screen tile nor a dock mount_on")

	def test_a_companion_mounts_on_an_app_it_requires(self):
		host = (_shipped_dock() or {}).get("mount_on")
		if not host:
			return
		self.assertTrue(host == "frappe" or host in _required_apps(),
			f"{APP} mounts on {host}, which is not in required_apps")

	def test_dock_entries_open_this_apps_sidebars(self):
		dock = _shipped_dock() or {}
		titles = {sidebar["title"] for sidebar in _shipped_sidebars()}
		for row in dock.get("items", []):
			self.assertTrue(row.get("icon") and row.get("title"), f"dock row needs icon and title: {row}")
			if row["link_type"] == "Sidebar":
				self.assertIn(row["link_to"], titles, f"dock row opens a sidebar {APP} does not ship")
			elif row["link_type"] == "Workspace":
				self.assertTrue(frappe.db.exists("Workspace", row["link_to"]), row)

	def test_every_workspace_module_ships_a_sidebar(self):
		modules = set(frappe.get_module_list(APP))
		with_sidebar = {sidebar["module"] for sidebar in _shipped_sidebars()}
		workspaces = frappe.get_all("Workspace",
			filters={"module": ["in", list(modules)], "public": 1}, pluck="module")
		self.assertEqual(set(workspaces) - with_sidebar, set())

	def test_sidebar_entries_resolve(self):
		self.assertTrue(_shipped_sidebars(), f"{APP} ships no module sidebar")
		broken = []
		for sidebar in _shipped_sidebars():
			self.assertIn(sidebar["module"], frappe.get_module_list(APP), sidebar["_path"])
			for item in sidebar.get("items", []):
				if item.get("type") != "Link":
					continue
				doctype = LINK_TARGETS.get(item.get("link_type"))
				if item.get("link_type") == "URL":
					ok = bool(item.get("url"))
				elif doctype:
					ok = bool(frappe.db.exists(doctype, item.get("link_to")))
					if ok and doctype == "DocType":
						ok = not frappe.get_meta(item["link_to"]).istable
				else:
					ok = False
				if not ok:
					broken.append(f"{sidebar['title']}: {item.get('label')} -> {item.get('link_to')}")
		self.assertEqual(broken, [])

	def test_tile_points_at_real_things(self):
		for tile in _apps_screen():
			logo = tile.get("logo", "")
			self.assertTrue(logo.startswith(f"/assets/{APP}/"), logo)
			asset = _package() / "public" / logo.removeprefix(f"/assets/{APP}/")
			self.assertTrue(asset.exists(), f"tile logo missing on disk: {asset}")
			self.assertTrue(tile.get("route", "").startswith("/desk/"), tile)
			self.assertTrue(callable(frappe.get_attr(tile["has_permission"])), tile)

	def test_tile_follows_document_access(self):
		for tile in _apps_screen():
			gate = frappe.get_attr(tile["has_permission"])
			frappe.set_user("Guest")
			self.assertFalse(gate(), "a website visitor was offered the tile")
			frappe.set_user(_desk_user("ai.trader.tile@example.com"))
			try:
				self.assertTrue(gate())
				with patch("frappe.permissions.get_doctypes_with_read", return_value=[]):
					self.assertFalse(gate(), "a user who reads none of the app's documents got the tile")
			finally:
				frappe.set_user("Administrator")

	def test_the_gate_never_raises(self):
		user = _desk_user("ai.trader.gate@example.com")
		for tile in _apps_screen():
			gate = frappe.get_attr(tile["has_permission"])
			frappe.set_user(user)
			try:
				with patch("frappe.get_module_list", side_effect=RuntimeError("boom")):
					self.assertTrue(gate(), "the gate hid the tile instead of failing open")
			except Exception as raised:  # noqa: BLE001
				self.fail(f"the app tile gate raised inside boot: {raised!r}")
			finally:
				frappe.set_user("Administrator")

	def test_the_gate_uses_no_version_specific_import(self):
		source = (_package() / "desk_navigation.py").read_text()
		self.assertNotIn("from frappe.utils.modules import", source)

	def test_tile_svg_is_valid_xml_with_explicit_fills(self):
		import xml.dom.minidom

		for tile in _apps_screen():
			asset = _package() / "public" / tile["logo"].removeprefix(f"/assets/{APP}/")
			xml.dom.minidom.parse(str(asset))
			self.assertNotIn("currentColor", asset.read_text())
