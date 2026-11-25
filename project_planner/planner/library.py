"""The planner's library: page categories, list types with their columns, list templates with their starter
lines, page templates and project templates. Edited in the app's Library screen, not in the desk.

Only Projects Managers and System Managers may change it. Changes apply to projects made afterwards;
a project keeps its own copies of what it was made from.
"""

import frappe
from frappe import _

MANAGERS = ("System Manager", "Projects Manager")


def _manager():
	frappe.only_for(MANAGERS)


def _data(data):
	return frappe.parse_json(data) or {}


# ── read ───────────────────────────────────────────────────────────────────────


@frappe.whitelist()
def get_library():
	_manager()
	types = frappe.get_all("Planner List Type", fields=["name", "icon", "pickable", "description"], order_by="creation asc")
	for t in types:
		t.columns = frappe.get_all(
			"Planner List Column",
			filters={"parent": t.name, "parenttype": "Planner List Type"},
			fields=["key", "label", "field_type", "options", "filled_by"],
			order_by="idx asc",
		)
	templates = frappe.get_all("Planner List Template", fields=["name", "list_type", "department", "show_for_company", "icon", "description", "content"], order_by="creation asc")
	for t in templates:
		t.lines = frappe.get_all(
			"Planner List Template Line",
			filters={"parent": t.name, "parenttype": "Planner List Template"},
			fields=["item", "qty", "unit", "sourcing", "note", "extra"],
			order_by="idx asc",
		)
		for line in t.lines:
			line.extra = frappe.parse_json(line.extra) if line.extra else {}
	return {
		"page_categories": frappe.get_all("Planner Page Category", fields=["name", "icon", "sort_order", "description"], order_by="sort_order asc, name asc"),
		"list_types": types,
		"companies": frappe.get_all("Company", pluck="name", order_by="name asc"),
		"list_templates": templates,
		"tags": template_tags(),
		"page_templates": frappe.get_all(
			"Event Brief Template",
			fields=["name", "template_name", "kind", "category", "page_category", "tags", "is_active", "description", "content"],
			order_by="kind asc, template_name asc",
		),
		"project_templates": frappe.get_all("Planner Template", fields=["name", "template_name", "project_type", "description"], order_by="template_name asc"),
		"project_types": frappe.get_all("Project Type", pluck="name", order_by="name asc"),
		"list_type_names": [t.name for t in types],
		"page_category_names": [c.name for c in frappe.get_all("Planner Page Category", fields=["name"])],
	}


# ── page categories ───────────────────────────────────────────────────────────


@frappe.whitelist(methods=["POST"])
def save_page_category(data):
	_manager()
	d = _data(data)
	name = (d.get("name") or d.get("category_name") or "").strip()
	if not name:
		frappe.throw(_("Give the category a name."))
	if frappe.db.exists("Planner Page Category", name):
		doc = frappe.get_doc("Planner Page Category", name)
	else:
		doc = frappe.get_doc({"doctype": "Planner Page Category", "category_name": name})
	doc.icon = (d.get("icon") or "").strip() or None
	doc.sort_order = int(d.get("sort_order") or 0)
	doc.description = (d.get("description") or "").strip() or None
	doc.save(ignore_permissions=True)
	return doc.name


@frappe.whitelist(methods=["POST"])
def delete_page_category(name):
	_manager()
	frappe.delete_doc("Planner Page Category", name, ignore_permissions=True)


# ── list types (columns) ──────────────────────────────────────────────────────


@frappe.whitelist(methods=["POST"])
def save_list_type(data):
	_manager()
	d = _data(data)
	name = (d.get("name") or "").strip()
	if not name:
		frappe.throw(_("Give the list type a name."))
	if frappe.db.exists("Planner List Type", name):
		doc = frappe.get_doc("Planner List Type", name)
		doc.columns = []  # rebuilt from the form; column keys are kept by the form so values stay with their column
	else:
		doc = frappe.get_doc({"doctype": "Planner List Type", "type_name": name})
	doc.icon = (d.get("icon") or "").strip() or None
	doc.pickable = 1 if d.get("pickable") else 0
	doc.description = (d.get("description") or "").strip() or None
	for col in d.get("columns") or []:
		if not (col.get("label") or "").strip():
			continue
		doc.append(
			"columns",
			{
				"key": col.get("key") or None,
				"label": col["label"].strip(),
				"field_type": col.get("field_type") or "Text",
				"options": (col.get("options") or "").strip() or None,
				"filled_by": col.get("filled_by") or "Tech team",
			},
		)
	doc.save(ignore_permissions=True)
	return doc.name


@frappe.whitelist(methods=["POST"])
def delete_list_type(name):
	_manager()
	frappe.delete_doc("Planner List Type", name, ignore_permissions=True)


# ── list templates (starter lines) ────────────────────────────────────────────


@frappe.whitelist(methods=["POST"])
def save_list_template(data):
	_manager()
	d = _data(data)
	name = (d.get("name") or "").strip()
	if not name or not d.get("list_type"):
		frappe.throw(_("A list template needs a name and a list type."))
	if frappe.db.exists("Planner List Template", name):
		doc = frappe.get_doc("Planner List Template", name)
		if doc.list_type != d["list_type"]:
			frappe.throw(_("A template stays with its list type."))
	else:
		doc = frappe.get_doc({"doctype": "Planner List Template", "template_name": name, "list_type": d["list_type"]})
	doc.department = (d.get("department") or "").strip() or None
	doc.show_for_company = (d.get("show_for_company") or "").strip() or None
	doc.icon = (d.get("icon") or "").strip() or None
	doc.description = (d.get("description") or "").strip() or None
	doc.content = d.get("content") or None
	doc.lines = []
	for line in d.get("lines") or []:
		if not (line.get("item") or "").strip():
			continue
		doc.append(
			"lines",
			{
				"item": line["item"].strip(),
				"qty": line.get("qty") or None,
				"unit": line.get("unit") or None,
				"sourcing": line.get("sourcing") or "Internal",
				"note": (line.get("note") or "").strip() or None,
				"extra": frappe.as_json(line.get("extra") or {}, indent=None),
			},
		)
	for line in doc.lines:
		if doc.show_for_company and not frappe.db.exists("Item Default", {"parent": line.item, "company": doc.show_for_company}):
			frappe.throw(_("{0} is not an item of {1}.").format(line.item, doc.show_for_company))
	doc.save(ignore_permissions=True)
	return doc.name


@frappe.whitelist(methods=["POST"])
def delete_list_template(name):
	_manager()
	frappe.delete_doc("Planner List Template", name, ignore_permissions=True)


# ── page templates ────────────────────────────────────────────────────────────


def template_tags():
	"""The tags templates can use, from the planner settings."""
	raw = frappe.db.get_single_value("Planner Settings", "template_tags") or ""
	return [t.strip() for t in raw.splitlines() if t.strip()]


def _remember_tags(tags):
	known = template_tags()
	merged = known + [t for t in tags if t and t not in known]
	frappe.db.set_single_value("Planner Settings", "template_tags", "\n".join(merged))


@frappe.whitelist(methods=["POST"])
def save_template_tags(tags):
	"""The tag list: removing a tag takes it off every template that has it."""
	_manager()
	chosen = [t.strip() for t in (frappe.parse_json(tags) if isinstance(tags, str) else tags) or [] if t and t.strip()]
	chosen = list(dict.fromkeys(chosen))
	gone = set(template_tags()) - set(chosen)
	if gone:
		for row in frappe.get_all("Event Brief Template", fields=["name", "tags"]):
			kept = [t for t in (row.tags or "").splitlines() if t.strip() and t.strip() not in gone]
			if kept != [t for t in (row.tags or "").splitlines() if t.strip()]:
				frappe.db.set_value("Event Brief Template", row.name, "tags", "\n".join(kept) or None)
	frappe.db.set_single_value("Planner Settings", "template_tags", "\n".join(chosen))
	return chosen


def _tags(value):
	"""Tags one per line: a list or a string both work."""
	items = value if isinstance(value, list) else str(value or "").splitlines()
	return "\n".join(dict.fromkeys(str(t).strip() for t in items if str(t).strip())) or None


@frappe.whitelist(methods=["POST"])
def save_page_template(data):
	_manager()
	d = _data(data)
	name = (d.get("name") or "").strip()
	if not name:
		frappe.throw(_("Give the page template a name."))
	if frappe.db.exists("Event Brief Template", name):
		doc = frappe.get_doc("Event Brief Template", name)
	else:
		doc = frappe.get_doc({"doctype": "Event Brief Template", "template_name": name})
	doc.kind = d.get("kind") or "brief"
	doc.category = d.get("category") or None
	doc.page_category = d.get("page_category") or None
	if "tags" in d:
		doc.tags = _tags(d.get("tags"))
	doc.is_active = 1 if d.get("is_active", 1) else 0
	doc.description = (d.get("description") or "").strip() or None
	doc.content = d.get("content") or ""
	doc.save(ignore_permissions=True)
	_remember_tags(doc.tags.splitlines() if doc.tags else [])
	return doc.name


@frappe.whitelist(methods=["POST"])
def delete_page_template(name):
	_manager()
	if frappe.db.get_value("Event Brief Template", name, "seeded"):
		frappe.throw(_("The core templates stay. Make a copy of one instead."))
	frappe.delete_doc("Event Brief Template", name, ignore_permissions=True)


# ── project templates ─────────────────────────────────────────────────────────


@frappe.whitelist(methods=["POST"])
def delete_project_template(name):
	_manager()
	frappe.delete_doc("Planner Template", name, ignore_permissions=True)
