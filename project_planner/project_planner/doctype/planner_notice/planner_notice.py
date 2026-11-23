from frappe.model.document import Document


class PlannerNotice(Document):
	"""One batched message about a project's item request, for the warehouse or the team (see planner/request_notify.py)."""
