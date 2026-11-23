"""Sending item lists to the warehouse: the rental app's Item Request, one per project.

A list of a pickable type is sent from its page or from its datasheet: the first send creates the project's
request, every later send (another list, or an update of this one) is a new version of it.
Only the table's internal lines go (item, qty, unit, note and the tech team's extra columns):
vendor and purchase lines are for operations to arrange outside the planner. Edits stay in the planner until someone
presses Send update. The warehouse answers in the rental app; the answer shows on the list.
Nothing of this exists on a site without the rental app.
"""

import frappe
from frappe import _
from frappe.utils import now_datetime

from project_planner.planner import request_notify

REQUEST = "Item Request"
LINE_KEYS = ("item", "qty", "unit", "note")
# request status -> list status in the planner
LIST_STATUS = {"Pending": "Sent to warehouse", "Accepted": "Accepted", "Rejected": "Rejected", "Checked out": "Checked out", "Returned": "Returned"}
OWNERS = ("Planner Page", "Planner Datasheet")


def enabled():
	return "rental_management" in frappe.get_installed_apps() and frappe.db.table_exists(REQUEST)


def rental():
	from rental_management.rental.doctype.item_request import item_request

	return item_request


def open_request(project):
	return rental().open_request("Project", project) if enabled() else None


def owner_doc(name):
	"""The list's page or datasheet: a list is either one of them."""
	dt = next((d for d in OWNERS if frappe.db.exists(d, name)), None)
	if not dt:
		frappe.throw(_("No list called {0}.").format(name))
	return frappe.get_doc(dt, name)


def is_pickable(doc):
	if doc.doctype == "Planner Page" and doc.page_kind != "List":
		return False
	return bool(frappe.db.get_value("Planner List Type", doc.list_type, "pickable"))


def line_filter(doc):
	"""The lines of this list: a page's lines or a datasheet's own rows."""
	return {"datasheet": doc.name} if doc.doctype == "Planner Datasheet" else {"page": doc.name}


def check_list(name, ptype="write"):
	from project_planner.planner.api import check_project

	doc = owner_doc(name)
	check_project(doc.project, ptype)
	if not is_pickable(doc):
		frappe.throw(_("Only lists the warehouse picks from are sent to the warehouse."))
	if not enabled():
		frappe.throw(_("The warehouse app is not installed on this site."))
	return doc


# ── API ───────────────────────────────────────────────────────────────────────


@frappe.whitelist()
def list_request(page):
	"""The send bar of a list: its request, whether it was sent, and whether edits are waiting to be sent."""
	from project_planner.planner.api import check_project

	doc = owner_doc(page)
	check_project(doc.project)
	if not enabled() or not is_pickable(doc):
		return {"enabled": False}
	name = open_request(doc.project)
	req = frappe.db.get_value(REQUEST, name, ["name", "status", "version"], as_dict=True) if name else None
	section = req and frappe.db.get_value(
		"Item Request Section", {"parent": req.name, "parenttype": REQUEST, "source": page}, ["status", "reject_reason", "answered_by", "answered_at", "changed"], as_dict=True
	)
	in_request = bool(section)
	return {
		"enabled": True,
		"request": req,
		"section": section or None,  # this list's own answer: Pending, Accepted or Rejected (with the reason)
		"lines": sent_lines(req.name, page) if section else [],  # the table as the warehouse has it
		"sent": in_request,
		"sent_at": doc.sent_at if in_request else None,
		"sent_by": doc.sent_by if in_request else None,
		"unsent": in_request and unsent_changes(doc),
	}


@frappe.whitelist(methods=["POST"])
def send_list(page):
	"""Send this list's table to the warehouse: the project's request gets it as a new version."""
	doc = check_list(page)
	lines = frappe.get_all(
		"Planner List Line", filters={**line_filter(doc), "sourcing": "Internal"}, fields=["name", *LINE_KEYS, "extra"], order_by="sort_order asc, creation asc"
	)
	if not lines:
		frappe.throw(_("No internal items to send: vendor and purchase items stay with operations. Withdraw the list if the warehouse has nothing to prepare."))
	cols = tech_columns(doc.list_type)
	keys = [c["key"] for c in cols]
	req = rental().send_section(
		"Project",
		doc.project,
		header(doc.project),
		{"source": page, "title": doc.title, "department": doc.get("list_section"), "icon": doc.icon, "columns": cols},
		[{"source": l.name, **{k: l.get(k) for k in LINE_KEYS}, "extra": picked(l.extra, keys)} for l in lines],
	)
	frappe.db.set_value(doc.doctype, page, {"sent_at": now_datetime(), "sent_by": frappe.session.user, "list_status": "Sent to warehouse"}, update_modified=False)
	request_notify.notice(doc.project, req.name, "Warehouse", "new" if req.version == 1 else ("changed" if req.needs_review else "updated"))
	return list_request(page)


@frappe.whitelist(methods=["POST"])
def withdraw_list(page):
	"""Take this list back out of the warehouse request."""
	doc = check_list(page)
	withdraw(doc)
	return list_request(page)


# ── helpers and hooks ─────────────────────────────────────────────────────────


def withdraw(doc):
	req = rental().withdraw_section("Project", doc.project, doc.name)
	if frappe.db.exists(doc.doctype, doc.name):
		frappe.db.set_value(doc.doctype, doc.name, {"sent_at": None, "sent_by": None, "list_status": "Draft"}, update_modified=False)
	if req:
		request_notify.notice(doc.project, req.name, "Warehouse", "withdrawn" if req.status == "Cancelled" else "updated")


def sent_lines(request, page):
	rows = frappe.get_all(
		"Item Request Line", filters={"parent": request, "parenttype": REQUEST, "section": page}, fields=["source", *LINE_KEYS, "extra", "changed"], order_by="idx asc"
	)
	for row in rows:
		row.extra = frappe.parse_json(row.extra) if row.extra else {}
	return rows


def tech_columns(list_type):
	"""The list type's extra columns the tech team fills: they travel with the table."""
	from project_planner.project_planner.doctype.planner_list_type.planner_list_type import columns

	return [{"key": c.key, "label": c.label, "field_type": c.field_type} for c in columns(list_type) if c.filled_by != "Warehouse"]


def picked(extra, keys):
	values = frappe.parse_json(extra) if extra else {}
	return {k: values[k] for k in keys if values.get(k) not in (None, "")} or None


def unsent_changes(doc):
	"""Lines edited, added or removed after the list was last sent."""
	if not doc.sent_at:
		return False
	edited = frappe.db.exists("Planner List Line", {**line_filter(doc), "tech_modified": [">", doc.sent_at]})
	return bool(edited or (doc.lines_removed_at and doc.lines_removed_at > doc.sent_at))


def header(project):
	p = frappe.db.get_value("Project", project, ["project_name", "customer", "ep_location", "expected_start_date", "expected_end_date"], as_dict=True)
	return {"title": p.project_name, "customer": p.customer, "location": p.ep_location, "start_date": p.expected_start_date, "end_date": p.expected_end_date}


def on_page_deleted(page):
	"""A sent list that is deleted leaves the request too."""
	if is_pickable(page) and page.sent_at and enabled():
		withdraw(page)


def on_request_update(doc, method=None):
	"""doc_events hook: each list shows the warehouse's answer for it, and the team hears of new answers."""
	if doc.reference_doctype != "Project":
		return
	before = {s.source: s.status for s in (doc.get_doc_before_save() or frappe._dict(sections=[])).sections}
	answered = [s for s in doc.sections if s.status in ("Accepted", "Rejected") and before.get(s.source) != s.status]
	if answered:
		request_notify.notice(doc.reference_name, doc.name, "Team", "answered", answered=answered)
	if doc.status in ("Checked out", "Returned") and doc.has_value_changed("status"):
		request_notify.notice(doc.reference_name, doc.name, "Team", None)
	for s in doc.sections:
		status = LIST_STATUS[doc.status] if doc.status in ("Checked out", "Returned") and s.status == "Accepted" else LIST_STATUS[s.status or "Pending"]
		for dt in OWNERS:
			if frappe.db.exists(dt, s.source):
				frappe.db.set_value(dt, s.source, "list_status", status, update_modified=False)
