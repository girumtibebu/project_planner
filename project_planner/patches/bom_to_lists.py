import frappe

from project_planner.planner import parts

OLD_KINDS = ("BOQ", "BOM")


def execute():
	"""Tech BOM pages become item lists of the Tech BOM list type, one per department section."""
	parts.ensure_list_types()
	if frappe.db.has_column("Planner Page", "department"):
		frappe.db.sql(
			"""update `tabPlanner Page` set page_kind = 'List', list_type = %s, list_section = department,
			list_status = coalesce(nullif(list_status, ''), boq_status, 'Draft') where page_kind in %s""",
			(parts.TECH_BOM, OLD_KINDS),
		)
	frappe.db.set_value("Deleted Document", {"deleted_doctype": ["in", ["Planner BOQ Line", "Planner BOM Line"]]}, "deleted_doctype", "Planner List Line", update_modified=False)

	for t in frappe.get_all("Planner Template", fields=["name", "parts", "snapshot"]):
		values = {}
		if t.parts:
			values["parts"] = frappe.as_json([part_key(p) for p in frappe.parse_json(t.parts)], indent=None)
		if t.snapshot:
			board = frappe.parse_json(t.snapshot)
			board["parts"] = [part_key(p) for p in board.get("parts") or []]
			for page in board.get("pages") or []:
				if page.get("page_kind") in OLD_KINDS:
					page.update(page_kind="List", list_type=parts.TECH_BOM, list_section=page.pop("department", None))
				page.pop("department", None)
			values["snapshot"] = frappe.as_json(board, indent=None)
		if values:
			frappe.db.set_value("Planner Template", t.name, values, update_modified=False)


def part_key(key):
	"""boq_audio -> list:Tech BOM:Audio"""
	if isinstance(key, str) and key.startswith("boq_"):
		return f"list:{parts.TECH_BOM}:{key[4:].capitalize()}"  # the key of that time; list_templates maps it on
	return key
