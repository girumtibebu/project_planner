import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, getdate

BUILT_IN = {"item", "qty", "unit", "sourcing", "note", "qty_booked", "line_status", "warehouse_note"}


class PlannerListType(Document):
	"""A kind of item list a project can have (e.g. Tech BOM) and its extra columns. Lists start
	blank or from a Planner List Template of the type."""

	def validate(self):
		keys = set(BUILT_IN)
		for col in self.columns:
			col.key = col.key or re.sub(r"[^a-z0-9]+", "_", col.label.lower()).strip("_") or f"column_{col.idx}"  # set once: renaming the label keeps the values
			if col.key in keys:
				frappe.throw(_("Two columns would share the key {0}. Give column {1} another label.").format(frappe.bold(col.key), frappe.bold(col.label)))
			keys.add(col.key)

	def on_trash(self):
		if frappe.db.exists("Planner Page", {"list_type": self.name}):
			frappe.throw(_("Projects still have {0} lists. Delete those first.").format(frappe.bold(self.name)))


def columns(list_type):
	"""The extra columns of a list type, in order."""
	if not list_type:
		return []
	return frappe.get_all(
		"Planner List Column",
		filters={"parent": list_type, "parenttype": "Planner List Type"},
		fields=["label", "key", "field_type", "filled_by", "options"],
		order_by="idx asc",
	)


def clean_values(cols, values):
	"""Keep only the type's columns, each value in its column's type."""
	values = frappe.parse_json(values) if isinstance(values, str) else (values or {})
	out = {}
	for col in cols:
		value = values.get(col.key)
		if value in (None, ""):
			continue
		if col.field_type == "Number":
			value = flt(value)
		elif col.field_type == "Check":
			value = cint(value)
		elif col.field_type == "Date":
			value = str(getdate(value))
		elif col.field_type == "Select":
			choices = [c.strip() for c in (col.options or "").splitlines() if c.strip()]
			if value not in choices:
				frappe.throw(_("{0} is not a choice for {1}.").format(frappe.bold(value), frappe.bold(col.label)))
		else:
			value = str(value)
		out[col.key] = value
	return out
