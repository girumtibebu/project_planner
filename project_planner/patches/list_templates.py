import frappe

from project_planner.planner import parts


def execute():
	"""List type sections become list templates. Each list, and each project template, points at its template."""
	parts.ensure_list_types()
	sections = frappe.db.sql(
		"select parent, section, icon from `tabPlanner List Section` where parenttype = 'Planner List Type' order by parent, idx", as_dict=True
	)
	for s in sections:
		if not template_for(s.parent, s.section):
			short = frappe.db.get_value("Planner List Type", s.parent, "short_name") or s.parent
			name = f"{s.section} {short}"
			if frappe.db.exists("Planner List Template", name):
				name = f"{name} ({s.parent})"
			frappe.get_doc(
				{"doctype": "Planner List Template", "template_name": name, "list_type": s.parent, "department": s.section, "icon": s.icon}
			).insert(ignore_permissions=True)
	frappe.db.delete("Planner List Section", {"parenttype": "Planner List Type"})

	for page in frappe.get_all("Planner Page", filters={"page_kind": "List", "list_template": ["is", "not set"]}, fields=["name", "list_type", "list_section"]):
		if template := template_for(page.list_type, page.list_section):
			frappe.db.set_value("Planner Page", page.name, "list_template", template, update_modified=False)

	for t in frappe.get_all("Planner Template", fields=["name", "parts", "snapshot"]):
		values = {}
		if t.parts:
			values["parts"] = frappe.as_json(part_keys(frappe.parse_json(t.parts)), indent=None)
		if t.snapshot:
			board = frappe.parse_json(t.snapshot)
			board["parts"] = part_keys(board.get("parts") or [])
			for page in board.get("pages") or []:
				if page.get("page_kind") == "List" and not page.get("list_template"):
					page["list_template"] = template_for(page.get("list_type"), page.get("list_section"))
			values["snapshot"] = frappe.as_json(board, indent=None)
		if values:
			frappe.db.set_value("Planner Template", t.name, values, update_modified=False)


def template_for(list_type, department):
	if list_type and department:
		return frappe.db.get_value("Planner List Template", {"list_type": list_type, "department": department})


def part_keys(keys):
	"""list:Tech BOM:Audio -> list:Audio BOM. A type without sections (list:<type>) has no template: it is dropped."""
	out = []
	for key in keys:
		bits = key.split(":", 2) if isinstance(key, str) and key.startswith("list:") else None
		if bits and len(bits) == 3:
			template = template_for(bits[1], bits[2])
			key = template and parts.list_key(template)
		elif bits and not frappe.db.exists("Planner List Template", bits[1]):
			key = None
		if key:
			out.append(key)
	return out
