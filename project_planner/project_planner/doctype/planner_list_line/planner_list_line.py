import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

from project_planner.planner.parts import list_company
from project_planner.project_planner.doctype.planner_list_type.planner_list_type import clean_values, columns

TECH_FIELDS = ("item", "qty", "unit", "sourcing", "note")


class PlannerListLine(Document):
	"""One line of a project's item list (e.g. a department's tech BOM): what the tech team asks the warehouse for."""

	def validate(self):
		if self.datasheet:
			project, list_type = frappe.db.get_value("Planner Datasheet", self.datasheet, ["project", "list_type"]) or (None, None)
			self.page = None
		else:
			project, kind, list_type = frappe.db.get_value("Planner Page", self.page, ["project", "page_kind", "list_type"]) or (None, None, None)
			if kind != "List":
				frappe.throw(_("List lines belong on a list page or a datasheet."))
		self.project = project
		company = list_company(page=self.page, datasheet=self.datasheet)
		if company and self.item and (self.is_new() or self.has_value_changed("item")):
			if not frappe.db.exists("Item Default", {"parent": self.item, "company": company}):
				frappe.throw(_("{0} is not an item of {1}. Pick it from the list.").format(self.item, company))
		cols = columns(list_type)
		values = clean_values(cols, self.extra)
		self.extra = frappe.as_json(values, indent=None) if values else None
		if self.is_new() or any(self.has_value_changed(f) for f in TECH_FIELDS) or self.tech_values_changed(cols, values):
			self.tech_modified = now_datetime()

	def tech_values_changed(self, cols, values):
		before = frappe.parse_json((self.get_doc_before_save() or {}).get("extra") or "{}") or {}
		return any(before.get(c.key) != values.get(c.key) for c in cols if c.filled_by == "Tech team")

	def on_trash(self):
		# the warehouse cannot see a deleted line, so the page remembers that lines went away
		if self.datasheet:
			frappe.db.set_value("Planner Datasheet", self.datasheet, "lines_removed_at", now_datetime(), update_modified=False)
		elif self.page:
			frappe.db.set_value("Planner Page", self.page, "lines_removed_at", now_datetime(), update_modified=False)


def has_permission(doc, ptype=None, user=None):
	if doc.datasheet:
		project = doc.project or frappe.db.get_value("Planner Datasheet", doc.datasheet, "project")
	else:
		project = doc.project or frappe.db.get_value("Planner Page", doc.page, "project")
	if not project:
		return False
	return frappe.has_permission("Project", "read" if ptype in ("read", "print") else "write", project, user=user)
