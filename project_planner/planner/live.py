"""Live project data: who is on a view, and when the project last changed. Views poll this every few seconds."""

import time

import frappe

from project_planner.planner.api import check_project

PRESENCE_SECONDS = 60  # no poll for this long and the user has left
EDITING_SECONDS = 45  # an edit this recent still counts as editing


def _key(project):
	return f"planner_presence:{project}"


def _stamp_key(project):
	return f"planner_stamp:{project}"


def _rows(seen):
	"""Who is on which views, and who edited in the last few seconds. Users who left are not listed."""
	now = time.time()
	return [
		{"user": user, "scopes": v["scopes"].split("|"), "editing": now - v.get("edited", 0) < EDITING_SECONDS}
		for user, v in sorted(seen.items())
		if v["scopes"] and now - v["ts"] < PRESENCE_SECONDS
	]


@frappe.whitelist(methods=["POST"])
def poll(project, scopes="", edited=0):
	"""Sent by an open project screen every few seconds: the views it is on, whether it edited just now,
	and who else is on which view. Also the project's change stamp, so the screen knows when to reload."""
	check_project(project, "read")
	now = time.time()
	seen = frappe.cache.get_value(_key(project)) or {}
	mine = seen.get(frappe.session.user, {})
	seen[frappe.session.user] = {
		"scopes": scopes or "",
		"ts": now,
		"edited": now if int(edited or 0) else mine.get("edited", 0),
	}
	frappe.cache.set_value(_key(project), seen, expires_in_sec=PRESENCE_SECONDS)
	stamp = frappe.cache.get_value(_stamp_key(project)) or {}
	return {"users": _rows(seen), "stamp": stamp.get("stamp", ""), "by": stamp.get("by", "")}


def _changed(project):
	"""A page, view, work item or list row of the project changed: the others' screens reload."""
	frappe.cache.set_value(_stamp_key(project), {"stamp": str(time.time_ns()), "by": frappe.session.user})


def notify_change(doc, method=None):
	project = doc.get("project")
	if project:
		_changed(project)


def notify_line_change(doc, method=None):
	project = frappe.db.get_value("Planner Page", doc.page, "project") if doc.get("page") else None
	if project:
		_changed(project)
