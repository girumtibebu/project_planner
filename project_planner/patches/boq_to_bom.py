import json

import frappe


def bom(text):
	return text.replace("BOQ", "BOM") if text else text


def execute():
	"""BOQ is called BOM now: page kinds, page titles and texts, template boards."""
	frappe.db.set_value("Planner Page", {"page_kind": "BOQ"}, "page_kind", "BOM", update_modified=False)
	for page in frappe.get_all("Planner Page", filters=[["title", "like", "%BOQ%"]], fields=["name", "title"]):
		frappe.db.set_value("Planner Page", page.name, "title", bom(page.title), update_modified=False)
	for page in frappe.get_all("Planner Page", filters=[["content", "like", "%BOQ%"]], fields=["name", "content"]):
		frappe.db.set_value("Planner Page", page.name, "content", bom(page.content), update_modified=False)
	for t in frappe.get_all("Planner Template", fields=["name", "description", "snapshot"]):
		# keys like boq_audio are lowercase and stay as they are
		frappe.db.set_value("Planner Template", t.name, {"description": bom(t.description), "snapshot": bom(t.snapshot)}, update_modified=False)
	frappe.db.set_value("Deleted Document", {"deleted_doctype": "Planner BOQ Line"}, "deleted_doctype", "Planner BOM Line", update_modified=False)
	for t in frappe.get_all("Event Brief Template", filters=[["content", "like", "%BOQ%"]], fields=["name", "content"]):
		frappe.db.set_value("Event Brief Template", t.name, "content", bom(t.content), update_modified=False)
