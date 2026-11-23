import frappe


def execute():
	"""BOM lines are item list lines now: rename the line doctype before the new one syncs."""
	for old in ("Planner BOQ Line", "Planner BOM Line"):
		if frappe.db.exists("DocType", old) and not frappe.db.exists("DocType", "Planner List Line"):
			frappe.rename_doc("DocType", old, "Planner List Line", force=True)
