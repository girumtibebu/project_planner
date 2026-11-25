"""Team notifications: the project alert sent to n8n, which posts it to Discord or Telegram.

The alert is kept in two read-only fields on Project:
- ep_notify_text: plain text (Discord and anything that reads text).
- ep_notify_html: the same message in Telegram-safe HTML (bold headings, no other tags).
A desk Webhook or the Telegram webhook can read either field.
It is sent when the project status changes, when the schedule is sent or updated, and when someone presses "Notify team".
n8n gets JSON: event, project, project_name, status, customer, url, note, text and html.
"""

import html

import frappe
from frappe import _
from frappe.utils import get_datetime, get_url

from project_planner.planner import schedule

SCHEDULE_HEADLINES = ("New Project Schedule", "Project Schedule Update")
HEADINGS = ("Project Update Alert!", "ITEM DETAILS:", "PROJECT TIMELINE:", *SCHEDULE_HEADLINES)


def build_text(project, note=None, headline=None):
	doc = frappe.get_doc("Project", project)
	# a schedule message has one title: its headline. A status change keeps the alert title above its status line.
	title = [headline] if headline else ["Project Update Alert!", f"Status changed to: {doc.status}"]
	out = [*title, "", f"Project: {doc.project_name}"]
	if doc.get("ep_location"):
		out.append(f"Location: {doc.ep_location}")
	equipment = schedule.equipment_lines(doc)
	if equipment:
		out += ["", "ITEM DETAILS:", *equipment]
	timeline = schedule.timeline_lines(doc)
	if timeline:
		out += ["", "PROJECT TIMELINE:", *timeline]
	if note and note.strip():
		out += ["", f"Note: {note.strip()}"]
	out += ["", f"Open project: {project_url(project)}"]
	return "\n".join(out)


def build_html(text):
	"""Telegram HTML: the headings in bold, everything else escaped as plain text."""
	return "\n".join(f"<b>{html.escape(line)}</b>" if line in HEADINGS else html.escape(line) for line in text.split("\n"))


def project_url(project):
	return get_url(f"/project-planner/{project}")


def qty(value):
	return f"{value:g}" if value is not None else ""


def fmt_day(value):
	return f"{get_datetime(value):%a %d %b %Y}"


# ── sending ───────────────────────────────────────────────────────────────────


@frappe.whitelist(methods=["POST"])
def notify_team(project, note=None, preview=0):
	"""Refresh the alert and, unless previewing, send it to n8n."""
	from project_planner.planner.api import check_project

	check_project(project, "write")
	text = refresh(project, note)
	if frappe.utils.cint(preview):
		return {"text": text, "sent": False}
	if not webhook_url():
		frappe.throw(_("Set the n8n webhook URL in Planner Settings first."))
	send(project, "manual", text, note)
	return {"text": text, "sent": True}


def on_project_update(doc, method=None):
	"""Project hook: tell the team when the status changes."""
	if doc.flags.in_insert or not doc.has_value_changed("status"):
		return
	text = refresh(doc.name)
	if webhook_url() and frappe.db.get_single_value("Planner Settings", "notify_on_status_change"):
		send(doc.name, "status_change", text)


def refresh(project, note=None, headline=None):
	"""Store the alert in the Project fields and return the plain text."""
	text = build_text(project, note, headline)
	frappe.db.set_value(
		"Project",
		project,
		{"ep_notify_text": text, "ep_notify_html": build_html(text)},
		update_modified=False,
	)
	return text


def webhook_url():
	return frappe.db.get_single_value("Planner Settings", "n8n_webhook_url")


def send(project, event, text, note=None):
	doc = frappe.db.get_value("Project", project, ["project_name", "status", "customer"], as_dict=True)
	html_text = frappe.db.get_value("Project", project, "ep_notify_html")
	payload = {"event": event, "project": project, **doc, "url": project_url(project), "note": note, "text": text, "html": html_text}
	frappe.enqueue(post, queue="short", url=webhook_url(), payload=payload, enqueue_after_commit=True)


def post(url, payload):
	import requests

	try:
		requests.post(url, json=payload, timeout=15).raise_for_status()
	except Exception:
		frappe.log_error(title="Planner: n8n notification failed", message=frappe.get_traceback())
