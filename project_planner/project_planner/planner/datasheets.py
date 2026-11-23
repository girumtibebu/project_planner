"""Datasheets: a table of live records from one source, shown as a page.

A datasheet stores only its definition (source, list page, filters, columns). Its rows are read
from the source each time, so nothing is copied and nothing goes stale. Only the sources and
fields listed here can be shown, so a datasheet cannot read arbitrary DocTypes.
"""

import frappe
from frappe import _
from frappe.utils import cint

OPERATORS = ("=", "!=", "in", "not in", "like")

SOURCES = {
	"Planner List Line": {
		"fields": ["item", "qty", "unit", "sourcing", "note", "sort_order"],
		"filter_fields": ["item", "unit", "sourcing"],
		"order_by": "sort_order asc, creation asc",
	},
	"Task": {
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
	if doc.source == "Planner List Line":
		if not doc.page:
			frappe.throw(_("A datasheet of list lines needs its list page."))
		if frappe.db.get_value("Planner Page", doc.page, "project") != doc.project:
			frappe.throw(_("The list page belongs to another project."))


def source_filters(doc):
	"""The filters that pin a datasheet to its own records."""
	if doc.source == "Planner List Line":
		return [["page", "=", doc.page]]
	return [["project", "=", doc.project]]


def shown_columns(doc):
	columns = frappe.parse_json(doc.columns) or []
	return columns or SOURCES[doc.source]["fields"]


@frappe.whitelist()
def datasheet_rows(name):
	"""The columns and the live rows of one datasheet."""
	doc = frappe.get_doc("Planner Datasheet", name)
	doc.check_permission("read")
	spec = SOURCES[doc.source]
	filters = source_filters(doc) + [list(row) for row in frappe.parse_json(doc.filters) or []]
	rows = frappe.get_all(
		doc.source,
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
		fields=["name", "title", "icon", "source", "page", "sort_order"],
		order_by="sort_order asc, creation asc",
	)


@frappe.whitelist(methods=["POST"])
def create_datasheet(project, title, source, page=None, columns=None, filters=None, sort_order=0):
	"""A new datasheet for a project. Only what the source allows is accepted."""
	frappe.has_permission("Planner Datasheet", "create", throw=True)
	doc = frappe.get_doc(
		{
			"doctype": "Planner Datasheet",
			"project": project,
			"title": (title or "").strip(),
			"source": source,
			"page": page if source == "Planner List Line" else None,
			"columns": frappe.as_json(frappe.parse_json(columns) or [], indent=None),
			"filters": frappe.as_json(frappe.parse_json(filters) or [], indent=None),
			"sort_order": cint(sort_order),
		}
	).insert()
	return doc.name
