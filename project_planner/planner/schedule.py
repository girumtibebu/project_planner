"""Event schedule on the project: title, location, the On switch, the time schedule, the equipment schedule and a note.

The rows live on Project.ep_time_schedule and Project.ep_equipment_schedule (the classic planner's tables).
Sending posts the schedule to the team (Discord/Telegram via n8n). The project remembers what was last sent,
so the page can show Send the first time and Update after a change.
"""

import hashlib
import json
from datetime import datetime

import frappe
from frappe.utils import cint, get_datetime, now_datetime

from project_planner.planner import notify

TIME_TABLE = "ep_time_schedule"
EQUIP_TABLE = "ep_equipment_schedule"
TIME_FIELDS = ("event_activity", "from_datetime", "to_datetime", "person", "location", "tag", "remark")
EQUIP_FIELDS = ("equipment_bundle", "quantity", "uom", "status", "vendor", "cost", "remark")


@frappe.whitelist()
def get_schedule(project):
	frappe.has_permission("Project", "read", project, throw=True)
	doc = frappe.get_doc("Project", project)
	return _payload(doc)


@frappe.whitelist(methods=["POST"])
def save_schedule(project, time=None, equipment=None, note=None, title=None, location=None, on=None):
	frappe.has_permission("Project", "write", project, throw=True)
	doc = frappe.get_doc("Project", project)
	doc.set(TIME_TABLE, [])
	for row in frappe.parse_json(time) or []:
		doc.append(TIME_TABLE, _time_row(row))
	doc.set(EQUIP_TABLE, [])
	for row in frappe.parse_json(equipment) or []:
		doc.append(EQUIP_TABLE, {key: row.get(key) for key in EQUIP_FIELDS})
	doc.ep_additional_remarks = note or ""
	doc.ep_schedule_title = title or ""
	doc.ep_location = location or ""
	doc.ep_schedule_on = cint(on)
	doc.save()
	notify.refresh(project)
	return _payload(doc)


@frappe.whitelist(methods=["POST"])
def send_schedule(project):
	"""Send the schedule to the team, or update what they have after a change."""
	frappe.has_permission("Project", "write", project, throw=True)
	doc = frappe.get_doc("Project", project)
	if not doc.ep_schedule_on:
		frappe.throw("Turn the schedule on before sending it")
	_check_complete(doc)
	digest = _digest(doc)
	headline = "Project Schedule Update" if doc.get("ep_schedule_sent_at") else "New Project Schedule"
	text = notify.refresh(project, headline=headline)
	notify.send(project, "schedule", text)
	frappe.db.set_value("Project", project, {"ep_schedule_sent_at": now_datetime(), "ep_schedule_sent_hash": digest})
	return get_schedule(project)


@frappe.whitelist()
def schedule_ics(project):
	"""Download the time schedule as a calendar file (.ics)."""
	frappe.has_permission("Project", "read", project, throw=True)
	rows = _complete(_time_sorted(frappe.get_doc("Project", project).get(TIME_TABLE) or []))
	stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
	events = [_vevent(row, stamp) for row in rows]
	lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Project Planner//EN", "CALSCALE:GREGORIAN", *events, "END:VCALENDAR"]
	frappe.response["type"] = "download"
	frappe.response["filename"] = f"{project}.ics"
	frappe.response["filecontent"] = "\r\n".join(lines) + "\r\n"


def timeline_lines(doc):
	"""PROJECT TIMELINE entries: activity type, then from and to."""
	return [
		f"•  {row.event_activity}: {get_datetime(row.from_datetime):%Y-%m-%d %H:%M:%S} to {get_datetime(row.to_datetime):%Y-%m-%d %H:%M:%S}"
		for row in _complete(_time_sorted(doc.get(TIME_TABLE) or []))
	]


def equipment_lines(doc):
	"""EQUIPMENT DETAILS entries: name, quantity and unit."""
	return [
		f"•  {row.equipment_bundle}: {row.quantity or 0:g}" + (f" {row.uom}" if row.uom else "")
		for row in doc.get(EQUIP_TABLE) or []
		if (row.equipment_bundle or "").strip()
	]


def _payload(doc):
	digest = _digest(doc)
	sent_at = doc.get("ep_schedule_sent_at")
	return {
		"title": doc.get("ep_schedule_title") or "",
		"location": doc.get("ep_location") or "",
		"on": bool(doc.get("ep_schedule_on")),
		"time": [row.as_dict() for row in _time_sorted(doc.get(TIME_TABLE) or [])],
		"equipment": [row.as_dict() for row in doc.get(EQUIP_TABLE) or []],
		"note": doc.get("ep_additional_remarks") or "",
		"sent_at": str(sent_at) if sent_at else None,
		"changed": bool(sent_at) and digest != doc.get("ep_schedule_sent_hash"),
		# what the team will get on the next Send or Update, built the same way as the message itself
		"preview": notify.build_text(doc.name, headline="Project Schedule Update" if sent_at else "New Project Schedule"),
	}


def _digest(doc):
	"""Fingerprint of everything the team sees; a change makes the schedule 'Update' again."""
	data = {
		"title": doc.get("ep_schedule_title") or "",
		"location": doc.get("ep_location") or "",
		"note": doc.get("ep_additional_remarks") or "",
		"time": [{key: str(row.get(key) or "") for key in TIME_FIELDS} for row in _time_sorted(doc.get(TIME_TABLE) or [])],
		"equipment": [{key: str(row.get(key) or "") for key in EQUIP_FIELDS} for row in doc.get(EQUIP_TABLE) or []],
	}
	return hashlib.sha1(json.dumps(data, sort_keys=True).encode()).hexdigest()


def _time_row(row):
	"""Saved as typed, so a half-filled row survives autosave. Sending checks every row (see _check_complete)."""
	data = {key: row.get(key) for key in TIME_FIELDS}
	data["from_datetime"] = _datetime(data.get("from_datetime"))
	data["to_datetime"] = _datetime(data.get("to_datetime"))
	return data


def _check_complete(doc):
	"""Before sending: every time row needs an activity, a from and a to, and the end is not before the start."""
	for row in doc.get(TIME_TABLE) or []:
		if not (row.event_activity or "").strip() or not row.from_datetime or not row.to_datetime:
			frappe.throw("Fill in the activity, from and to of every time row before sending")
		if get_datetime(row.to_datetime) < get_datetime(row.from_datetime):
			frappe.throw(f"{row.event_activity}: the end is before the start")
	for row in doc.get(EQUIP_TABLE) or []:
		if not (row.equipment_bundle or "").strip():
			frappe.throw("Fill in the equipment name of every equipment row before sending")


def _datetime(value):
	"""Accepts the browser's 'YYYY-MM-DDTHH:MM' or Frappe's 'YYYY-MM-DD HH:MM:SS'."""
	return get_datetime(str(value).replace("T", " ")[:19]) if value else None


def _time_sorted(rows):
	# rows still being filled in have no start yet; they sort first
	return sorted(rows, key=lambda row: get_datetime(row.from_datetime) if row.from_datetime else datetime.min)


def _complete(rows):
	return [row for row in rows if (row.event_activity or "").strip() and row.from_datetime and row.to_datetime]


def _vevent(row, stamp):
	start, end = get_datetime(row.from_datetime), get_datetime(row.to_datetime)
	return "\r\n".join(
		[
			"BEGIN:VEVENT",
			f"UID:{row.name}@project-planner",
			f"DTSTAMP:{stamp}",
			f"DTSTART:{start:%Y%m%dT%H%M%S}",
			f"DTEND:{end:%Y%m%dT%H%M%S}",
			f"SUMMARY:{_escape(row.event_activity)}",
			f"DESCRIPTION:{_escape(row.remark or '')}",
			"END:VEVENT",
		]
	)


def _escape(text):
	return str(text).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")
