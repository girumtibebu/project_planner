import frappe

DOCTYPES = ["Equipment Bundle Item", "Equipment Bundle", "Event Activity"]


def execute():
	"""Classic schedule data: only the classic app used these."""
	for doctype in DOCTYPES:
		if frappe.db.exists("DocType", doctype):
			frappe.delete_doc("DocType", doctype, force=True, ignore_permissions=True)
