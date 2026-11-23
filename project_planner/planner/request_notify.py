"""Notifications about a project's item request: sent when a list is sent and when the warehouse answers.

Each one notifies the users in-app and is kept as a Planner Notice: title, text, link,
recipients and a payload, for other channels (e.g. Telegram) to pick up via messages().
"""

import frappe
from frappe.utils import get_url, now_datetime

from project_planner.planner.notify import fmt_day, project_url, qty

NOTICE = "Planner Notice"
REQUEST = "Item Request"
TEAM_STATUSES = ("Accepted", "Rejected", "Checked out", "Returned")
WAREHOUSE_TITLES = {
	"new": "📦 New item request",
	"updated": "✏️ Item request updated",
	"changed": "✏️ Item request changed",
	"withdrawn": "🗑️ Item request withdrawn",
}
TEAM_TITLES = {
	"Checked out": ("checked_out", "🚚 Items checked out for the event"),
	"Returned": ("returned", "↩️ Items returned to the warehouse"),
}


def notice(project, request, audience, event, answered=None):
	"""Build the message from the request as it is now, keep it and notify in-app.
	event: for the warehouse new / updated / changed / withdrawn; for the team "answered" (the
	lists just accepted or rejected, in answered) or None to follow the status (checked out, returned)."""
	try:
		message = build(request, audience, event, answered)
		if not message:
			return None
		doc = frappe.get_doc({"doctype": NOTICE, "project": project, "request": request, "audience": audience, "sent": 1, "sent_at": now_datetime(), **message})
		doc.insert(ignore_permissions=True)
		notify_in_app(doc)
		return doc
	except Exception:
		# a notification never stops a send or an answer
		frappe.log_error(title="Planner: request notice failed", message=frappe.get_traceback())


def build(request, audience, event, answered=None):
	req = frappe.get_doc(REQUEST, request)
	if audience == "Team" and event == "answered":
		title, lead = answer_text(answered or [])
	elif audience == "Team":
		event, title = TEAM_TITLES.get(req.status, (None, None))
		lead = []
	else:
		title = WAREHOUSE_TITLES.get(event)
		last = req.versions[-1] if req.versions else None
		lead = [f"v{last.version}: {last.section} — {last.summary}"] if last and event != "new" else []
	if not title:
		return None
	lines = {}
	for line in req.lines:
		lines.setdefault(line.section, []).append(line)
	sections = [
		{
			"title": s.title,
			"department": s.department,
			"icon": s.icon,
			"status": s.status,
			"reject_reason": s.reject_reason,
			"changed": bool(s.changed),
			"removed": [r for r in (s.removed or "").split("\n") if r],
			"lines": [{"item": l.item, "qty": l.qty, "unit": l.unit, "note": l.note, "changed": bool(l.changed)} for l in lines.get(s.source, [])],
		}
		for s in req.sections
	]
	link = get_url(f"/rental/requests/{req.name}") if audience == "Warehouse" else project_url(req.reference_name)
	users = warehouse_users() if audience == "Warehouse" else team_users(req)
	body = [] if event in ("withdrawn", "answered") else section_lines(sections, event)
	text = "\n".join([title, f"✅ Project: {req.title}", *event_lines(req), "", *lead, *body, "", f"🔗 {link}"])
	payload = {
		"event": event,
		"audience": audience,
		"project": req.reference_name,
		"project_name": req.title,
		"request": req.name,
		"version": req.version,
		"status": req.status,
		"customer": req.customer,
		"location": req.location,
		"start_date": str(req.start_date) if req.start_date else None,
		"end_date": str(req.end_date) if req.end_date else None,
		"answered": [{"title": a.title, "status": a.status, "reject_reason": a.reject_reason} for a in answered or []],
		"sections": sections,
		"link": link,
		"recipients": users,
		"text": text,
	}
	return {"title": title, "text": text, "link": link, "recipients": "\n".join(users), "payload": frappe.as_json(payload, indent=None)}


def answer_text(answered):
	"""Title and one line per list the warehouse just answered."""
	accepted = [a.title for a in answered if a.status == "Accepted"]
	rejected = [a.title for a in answered if a.status == "Rejected"]
	if accepted and not rejected:
		title = f"✅ Warehouse accepted {', '.join(accepted)}"
	elif rejected and not accepted:
		title = f"❌ Warehouse rejected {', '.join(rejected)}"
	else:
		title = "📋 Warehouse answered the item request"
	lead = [f"✅ {a.title}: accepted" if a.status == "Accepted" else f"❌ {a.title}: rejected. Reason: {a.reject_reason}" for a in answered]
	return title, lead


def event_lines(req):
	out = []
	if req.customer:
		out.append(f"👤 Client: {frappe.db.get_value('Customer', req.customer, 'customer_name') or req.customer}")
	if req.location:
		out.append(f"📍 Venue: {req.location}")
	if req.start_date:
		end = f" → {fmt_day(req.end_date)}" if req.end_date and req.end_date != req.start_date else ""
		out.append(f"🗓️ Dates: {fmt_day(req.start_date)}{end}")
	return out


def section_lines(sections, event):
	"""Per list its line count; for a change since accepted, only what changed."""
	out = []
	for s in sections:
		head = f"{s['icon'] or '📦'} {s['title']}"
		if event == "changed":
			changed = [l for l in s["lines"] if l["changed"]]
			if not (s["changed"] or changed or s["removed"]):
				continue
			bits = [f"{len(changed)} line{'' if len(changed) == 1 else 's'} changed"] if changed else []
			if s["removed"]:
				bits.append(f"{len(s['removed'])} removed")
			out.append(f"{head}: {', '.join(bits) or 'added'}")
			out += [f"  • {l['item']}: {qty(l['qty'])} {l['unit'] or ''}".rstrip() for l in changed]
			out += [f"  • removed: {r}" for r in s["removed"]]
		else:
			out.append(f"{head}: {len(s['lines'])} line{'' if len(s['lines']) == 1 else 's'}")
	return out


def warehouse_users():
	role = frappe.db.get_single_value("Planner Settings", "warehouse_role") or "Stock User"
	return enabled_users(frappe.get_all("Has Role", filters={"role": role, "parenttype": "User"}, pluck="parent"))


def team_users(req):
	"""Who asked: whoever sent the lists, and the lists' creators."""
	pages = [s.source for s in req.sections] or ["-"]
	people = frappe.get_all("Planner Page", filters={"name": ["in", pages]}, fields=["owner", "sent_by"])
	return enabled_users([req.requested_by, *(p.owner for p in people), *(p.sent_by for p in people)])


def enabled_users(users):
	users = {u for u in users if u and u not in ("Administrator", "Guest")}
	return sorted(frappe.get_all("User", filters={"name": ["in", list(users) or ["-"]], "enabled": 1, "user_type": "System User"}, pluck="name"))


def notify_in_app(notice):
	from frappe.desk.doctype.notification_log.notification_log import enqueue_create_notification

	users = [u for u in (notice.recipients or "").split("\n") if u]
	if not users:
		return
	enqueue_create_notification(
		users,
		{
			"type": "Alert",
			"subject": f"{notice.title}: {frappe.db.get_value(REQUEST, notice.request, 'title')}",
			"email_content": frappe.utils.escape_html(notice.text).replace("\n", "<br>"),
			"document_type": REQUEST,
			"document_name": notice.request,
			"link": notice.link,
		},
	)


# ── API: the messages, for Telegram or any other channel later ────────────────


@frappe.whitelist()
def messages(since=None, audience=None, limit=50):
	"""Notices, newest first: title, text, link, recipients and the payload as data.
	since: only those sent after this datetime, so a poller can pick up where it stopped."""
	frappe.has_permission(NOTICE, "read", throw=True)
	filters = {"sent": 1}
	if since:
		filters["sent_at"] = [">", since]
	if audience:
		filters["audience"] = audience
	rows = frappe.get_list(
		NOTICE,
		filters=filters,
		fields=["name", "project", "request", "audience", "sent_at", "title", "text", "link", "recipients", "payload"],
		order_by="sent_at desc, creation desc",
		limit_page_length=min(int(limit or 50), 200),
	)
	for row in rows:
		row.payload = frappe.parse_json(row.payload) if row.payload else None
		row.recipients = [u for u in (row.recipients or "").split("\n") if u]
	return rows
