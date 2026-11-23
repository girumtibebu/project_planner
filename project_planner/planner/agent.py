"""Endpoints for an AI assistant, or any script: create work items and follow their status.

Sign in with a Frappe API key of a user who can use the project:

    Authorization: token <api_key>:<api_secret>

Every call runs with that user's permissions. Writes go through the same code as the app.
"""

import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate, today

from project_planner.planner.api import check_project, create_item, update_item

CLOSED_STATUSES = ("Completed", "Cancelled", "Template")  # the same as the app: anything else is open
SUMMARY_FIELDS = ["name", "subject", "type", "status", "ep_state", "priority", "exp_start_date", "exp_end_date", "project"]


def _state(project, state):
	"""A state by its title in the project's type, or by its name."""
	if not state:
		return None
	ptype = frappe.db.get_value("Project", project, "project_type")
	found = frappe.db.get_value("Planner State", {"project_type": ptype, "title": state}, "name") if ptype else None
	found = found or (state if frappe.db.exists("Planner State", state) else None)
	if not found:
		frappe.throw(_("No state called {0} in this project").format(frappe.bold(state)))
	return found


def _state_titles():
	return {s.name: s.title for s in frappe.get_all("Planner State", fields=["name", "title"])}


def _summary(row, titles=None):
	titles = titles or _state_titles()
	return {
		"name": row["name"],
		"subject": row["subject"],
		"type": row.get("type"),
		"status": row.get("status"),
		"state": titles.get(row.get("ep_state")) or row.get("ep_state"),
		"priority": row.get("priority"),
		"start": str(row["exp_start_date"])[:10] if row.get("exp_start_date") else None,
		"due": str(row["exp_end_date"])[:10] if row.get("exp_end_date") else None,
		"project": row["project"],
	}


@frappe.whitelist(methods=["POST"])
def create_work_item(project, subject, type=None, state=None, priority=None, start_date=None, due_date=None, description=None, assignees=None):
	"""Create a work item in a project. state is a state title, e.g. "Planned"; assignees is a list of user emails."""
	check_project(project, "write")
	data = {"subject": subject, "description": description, "priority": priority, "exp_start_date": start_date or None, "exp_end_date": due_date or None}
	if type:
		data["type"] = type
	if state:
		data["ep_state"] = _state(project, state)
	if assignees:
		data["assignees"] = frappe.parse_json(assignees) if isinstance(assignees, str) else assignees
	item = create_item(project, {k: v for k, v in data.items() if v is not None})
	return _summary(frappe.db.get_value("Task", item["name"], SUMMARY_FIELDS, as_dict=True))


@frappe.whitelist()
def list_work_items(project, state=None, type=None, open_only=1, limit=50):
	"""Work items of a project, newest changes first. open_only: leave out completed and cancelled ones."""
	check_project(project, "read")
	filters = {"project": project}
	if type:
		filters["type"] = type
	if state:
		filters["ep_state"] = _state(project, state)
	if cint(open_only):
		filters["status"] = ["not in", list(CLOSED_STATUSES)]
	rows = frappe.get_all("Task", filters=filters, fields=SUMMARY_FIELDS, order_by="modified desc", limit=min(cint(limit) or 50, 200))
	titles = _state_titles()
	return [_summary(row, titles) for row in rows]


@frappe.whitelist()
def get_work_item(name):
	"""One work item with its description."""
	doc = frappe.get_doc("Task", name)
	doc.check_permission("read")
	result = _summary(doc.as_dict())
	result["description"] = doc.description
	return result


@frappe.whitelist(methods=["POST"])
def set_work_item_state(name, state):
	"""Move a work item to another state, by the state's title."""
	doc = frappe.get_doc("Task", name)
	doc.check_permission("write")
	update_item(name, frappe.as_json({"ep_state": _state(doc.project, state)}))
	return _summary(frappe.db.get_value("Task", name, SUMMARY_FIELDS, as_dict=True))


@frappe.whitelist()
def project_status(project):
	"""How a project is going: counts by state, what is overdue, and what is due in the next 7 days."""
	check_project(project, "read")
	rows = frappe.get_all("Task", filters={"project": project}, fields=SUMMARY_FIELDS, limit=5000)
	titles = _state_titles()
	open_rows = [r for r in rows if r.get("status") not in CLOSED_STATUSES]
	by_state = {}
	for row in open_rows:
		label = titles.get(row.get("ep_state")) or row.get("ep_state") or "No state"
		by_state[label] = by_state.get(label, 0) + 1
	now = getdate(today())
	overdue = [r for r in open_rows if r.get("exp_end_date") and getdate(r["exp_end_date"]) < now]
	due_soon = [r for r in open_rows if r.get("exp_end_date") and now <= getdate(r["exp_end_date"]) <= getdate(add_days(now, 7))]
	return {
		"project": project,
		"total": len(rows),
		"open": len(open_rows),
		"completed": sum(1 for r in rows if r.get("status") == "Completed"),
		"by_state": by_state,
		"overdue": [_summary(r, titles) for r in overdue[:20]],
		"due_this_week": [_summary(r, titles) for r in due_soon[:20]],
	}
