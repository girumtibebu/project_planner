import frappe
from frappe import _
from frappe.model.document import Document


class PlannerTemplate(Document):
	"""A set of project parts (brief, tech BOMs, lists) that a new project starts with."""

	def validate(self):
		from project_planner.planner.parts import by_key

		parts = frappe.parse_json(self.parts) or []
		known = by_key()
		unknown = [p for p in parts if p not in known]
		if unknown:
			frappe.throw(_("Unknown parts: {0}").format(", ".join(map(str, unknown))))
		self.parts = frappe.as_json(parts, indent=None)
