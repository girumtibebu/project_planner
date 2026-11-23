import frappe

from project_planner.planner.parts import BOM_TEXT, TECH_BOM


def execute():
	"""The Tech BOM templates get page text for new lists (lists made before keep their own)."""
	for name in frappe.get_all("Planner List Template", filters={"list_type": TECH_BOM}, pluck="name"):
		if not frappe.db.get_value("Planner List Template", name, "content"):
			frappe.db.set_value("Planner List Template", name, "content", BOM_TEXT, update_modified=False)
