"""Datasheets: a table above a document. The table is either the datasheet's own rows (lines of
Planner List Line that point at it) or live work items of the project. The document below it is
the datasheet's content, edited like a page.

Only the sources and fields listed here can be shown, so a datasheet cannot read arbitrary DocTypes.
"""

import frappe
from frappe import _
from frappe.utils import cint

OPERATORS = ("=", "!=", "in", "not in", "like")

SOURCES = {
	"Own table": {
		"doctype": "Planner List Line",
		"fields": ["item", "qty", "unit", "sourcing", "note", "sort_order"],
		"filter_fields": ["item", "unit", "sourcing"],
		"order_by": "sort_order asc, creation asc",
	},
	"Task": {
		"doctype": "Task",
		"fields": ["subject", "type", "status", "priority", "ep_state", "ep_action_category", "assigned_to", "exp_start_date", "exp_end_date"],
		"filter_fields": ["type", "status", "priority", "ep_state", "ep_action_category"],
		"order_by": "exp_start_date asc, creation asc",
	},
}

MAX_ROWS = 500


def check_definition(source, columns, filters):
	"""Raise if the source, columns or filters are not allowed. Pure, so it can be tested without the database."""
	if source not in SOURCES:
		frappe.throw(_("A datasheet can show {0}, not {1}.").format(", ".join(SOURCES), source))
	spec = SOURCES[source]
	bad_columns = [c for c in columns if c not in spec["fields"]]
	if bad_columns:
		frappe.throw(_("{0} has no column {1}.").format(source, ", ".join(bad_columns)))
	for row in filters:
		if not isinstance(row, (list, tuple)) or len(row) != 3:
			frappe.throw(_("A filter is [field, operator, value]."))
		field, operator, _value = row
		if field not in spec["filter_fields"] or operator not in OPERATORS:
			frappe.throw(_("{0} cannot be filtered on {1} {2}.").format(source, field, operator))


def validate_definition(doc):
	columns = frappe.parse_json(doc.columns) or []
	filters = frappe.parse_json(doc.filters) or []
	check_definition(doc.source, columns, filters)


def source_filters(doc):
	"""The filters that pin a datasheet to its own records."""
	if doc.source == "Own table":
		return [["datasheet", "=", doc.name]]
	return [["project", "=", doc.project]]


def shown_columns(doc):
	columns = frappe.parse_json(doc.columns) or []
	return columns or SOURCES[doc.source]["fields"]


@frappe.whitelist()
def datasheet_rows(name):
	"""The columns and the rows of one datasheet, read from its source."""
	doc = frappe.get_doc("Planner Datasheet", name)
	doc.check_permission("read")
	spec = SOURCES[doc.source]
	filters = source_filters(doc) + [list(row) for row in frappe.parse_json(doc.filters) or []]
	rows = frappe.get_all(
		spec["doctype"],
		filters=filters,
		fields=shown_columns(doc),
		order_by=spec["order_by"],
		limit_page_length=MAX_ROWS,
	)
	return {"title": doc.title, "source": doc.source, "columns": shown_columns(doc), "rows": rows}


@frappe.whitelist()
def list_datasheets(project):
	"""The datasheets of a project, in their sidebar order."""
	frappe.has_permission("Project", "read", project, throw=True)
	return frappe.get_all(
		"Planner Datasheet",
		filters={"project": project},
		fields=["name", "title", "icon", "source", "list_type", "sort_order", "is_locked", "owner"],
		order_by="sort_order asc, creation asc",
	)


@frappe.whitelist(methods=["POST"])
def create_from_template(project, template):
	"""A datasheet made from an equipment template: its columns, starter lines and document."""
	frappe.has_permission("Planner Datasheet", "create", throw=True)
	return datasheet_from_template(project, template)


def datasheet_from_template(project, template, sort_order=0):
	"""The one way a datasheet is made from a template, for the picker and for project templates alike."""
	tpl = frappe.get_doc("Planner List Template", template)
	sheet = frappe.get_doc(
		{
			"doctype": "Planner Datasheet",
			"project": project,
			"title": tpl.template_name,
			"icon": tpl.icon,
			"list_type": tpl.list_type,
			"item_company": tpl.show_for_company,
			"source": "Own table",
			"content": tpl.content,
			"sort_order": cint(sort_order),
		}
	).insert(ignore_permissions=True)
	for i, line in enumerate(tpl.lines or []):
		frappe.get_doc(
			{
				"doctype": "Planner List Line",
				"datasheet": sheet.name,
				"item": line.item,
				"qty": line.qty,
				"unit": line.unit or "pcs",
				"sourcing": line.sourcing or "Internal",
				"note": line.note,
				"extra": line.extra,
				"sort_order": i,
			}
		).insert()
	return sheet.name


@frappe.whitelist(methods=["POST"])
def create_datasheet(project, title, source="Own table", list_type=None, columns=None, filters=None, sort_order=0):
	"""A new datasheet for a project. Only what the source allows is accepted."""
	frappe.has_permission("Planner Datasheet", "create", throw=True)
	doc = frappe.get_doc(
		{
			"doctype": "Planner Datasheet",
			"project": project,
			"title": (title or "").strip(),
			"source": source,
			"list_type": list_type or None,
			"columns": frappe.as_json(frappe.parse_json(columns) or [], indent=None),
			"filters": frappe.as_json(frappe.parse_json(filters) or [], indent=None),
			"sort_order": cint(sort_order),
		}
	).insert()
	return doc.name
