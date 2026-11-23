import frappe


def execute():
	"""BOQ is called BOM now: rename the line doctype before the new one syncs."""
	if frappe.db.exists("DocType", "Planner BOQ Line") and not frappe.db.exists("DocType", "Planner BOM Line"):
		frappe.rename_doc("DocType", "Planner BOQ Line", "Planner BOM Line", force=True)
