"""Share a project's pages: a public link that expires, a PDF for clients, and the team link.

Anyone who can use a project can make links for now. A public link shows its pages read-only,
without signing in, until its expiry date or until it is revoked.
"""

import re
import secrets

import frappe
from frappe import _
from frappe.utils import add_days, cint, escape_html, md_to_html, nowdate, sanitize_html

from project_planner.planner.api import check_project

HEADING = re.compile(r"<h([1-3])([^>]*)>(.*?)</h\1>", re.S | re.I)


def _pages(project, pages, all_pages):
	every = frappe.get_all(
		"Planner Page",
		filters={"project": project},
		fields=["name", "title", "icon", "content", "page_kind"],
		order_by="sort_order asc, creation asc",
	)
	if cint(all_pages):
		return every
	wanted = set(frappe.parse_json(pages) or [])
	return [p for p in every if p.name in wanted]


def _body(content):
	"""Stored content is HTML from the editor, or Markdown from a template: both become sanitised HTML."""
	text = content or ""
	if not re.search(r"<[a-zA-Z][^>]*>", text):
		text = md_to_html(text) or ""
	return sanitize_html(text)


def _structure(pages):
	"""Each page as a section with ids on its headings, and the table of contents that points at them."""
	nav, sections = [], []
	for n, page in enumerate(pages):
		pid = f"p{n}"
		headings = []

		def anchor(m, pid=pid, headings=headings):
			hid = f"{pid}-h{len(headings)}"
			text = re.sub(r"<[^>]+>", "", m.group(3)).strip()
			if text:
				headings.append({"id": hid, "level": int(m.group(1)), "text": escape_html(text)})
			return f'<h{m.group(1)} id="{hid}">{m.group(3)}</h{m.group(1)}>'

		body = HEADING.sub(anchor, _body(page.content))
		body = body.replace("<table", '<div class="table-wrap"><table').replace("</table>", "</table></div>")
		title = escape_html(page.title or "")
		# a Lucide icon needs the planner's styles, which the public page does not load: emoji only
		icon = "" if (page.icon or "").startswith("lucide-") else escape_html(page.icon or "")
		nav.append({"id": pid, "title": title, "icon": icon, "headings": headings})
		sections.append({"id": pid, "title": title, "icon": icon, "body": body})
	return nav, sections


def _share_url(token):
	return f"/shared?t={token}"


@frappe.whitelist(methods=["POST"])
def create_share(project, kind, pages=None, all_pages=1, expires_days=None):
	"""A public link to some pages. It expires after expires_days."""
	check_project(project, "read")
	if kind not in ("Public link", "PDF"):
		frappe.throw(_("Choose a public link or a PDF."))
	if kind == "Public link" and cint(expires_days) < 1:
		frappe.throw(_("Set how many days the public link lasts."))
	doc = frappe.get_doc(
		{
			"doctype": "Planner Share",
			"project": project,
			"kind": kind,
			"token": secrets.token_urlsafe(24),
			"all_pages": cint(all_pages),
			"pages": frappe.as_json(frappe.parse_json(pages) or []),
			"expires_on": add_days(nowdate(), cint(expires_days)) if kind == "Public link" else None,
		}
	).insert()
	return {"name": doc.name, "url": _share_url(doc.token), "expires_on": str(doc.expires_on) if doc.expires_on else None}


@frappe.whitelist()
def list_shares(project):
	check_project(project, "read")
	rows = frappe.get_all(
		"Planner Share",
		filters={"project": project, "kind": "Public link"},
		fields=["name", "token", "all_pages", "pages", "expires_on", "revoked", "owner", "creation"],
		order_by="creation desc",
		limit=100,
	)
	for row in rows:
		row["url"] = _share_url(row.token)
	return rows


@frappe.whitelist(methods=["POST"])
def revoke_share(name):
	doc = frappe.get_doc("Planner Share", name)
	check_project(doc.project, "read")
	doc.revoked = 1
	doc.save()
	return {"name": doc.name, "revoked": 1}


@frappe.whitelist(allow_guest=True)
def get_shared(t):
	"""What a public link shows: the project's name, a table of contents and the chosen pages, read-only."""
	share = frappe.db.get_value(
		"Planner Share",
		{"token": t or "", "kind": "Public link"},
		["project", "pages", "all_pages", "expires_on", "revoked"],
		as_dict=True,
	)
	if not share or share.revoked:
		return {"error": _("This link is no longer active.")}
	if share.expires_on and str(share.expires_on) < nowdate():
		return {"error": _("This link has expired.")}
	project_name = escape_html(frappe.db.get_value("Project", share.project, "project_name") or share.project)
	nav, sections = _structure(_pages(share.project, share.pages, share.all_pages))
	return {
		"project_name": project_name,
		"expires_on": str(share.expires_on) if share.expires_on else None,
		"nav": nav,
		"sections": sections,
	}


@frappe.whitelist()
def export_pdf(project, pages=None, all_pages=0):
	"""A PDF of the chosen pages, for clients. Recorded as a share, without an expiry."""
	check_project(project, "read")
	from frappe.utils.pdf import get_pdf

	chosen = _pages(project, pages, all_pages)
	if not chosen:
		frappe.throw(_("Choose at least one page."))
	project_name = frappe.db.get_value("Project", project, "project_name") or project
	frappe.get_doc(
		{
			"doctype": "Planner Share",
			"project": project,
			"kind": "PDF",
			"token": secrets.token_urlsafe(24),
			"all_pages": cint(all_pages),
			"pages": frappe.as_json([p.name for p in chosen]),
		}
	).insert()
	_nav, sections = _structure(chosen)
	body = "".join(f'<section class="page"><h1>{s["icon"]} {s["title"]}</h1>{s["body"]}</section>' for s in sections)
	html = (
		'<html><head><meta charset="utf-8"><style>'
		"body{font-family:Inter,Arial,sans-serif;color:#171717;font-size:12pt;line-height:1.5}"
		".page{page-break-after:always}.page:last-child{page-break-after:auto}"
		"h1{font-size:20pt;margin:0 0 12pt}table{border-collapse:collapse;width:100%}"
		"td,th{border:1px solid #d4d4d4;padding:4pt 6pt;text-align:left}"
		"</style></head><body>" + f"<p>{escape_html(project_name)}</p>" + body + "</body></html>"
	)
	frappe.local.response.filename = f"{frappe.scrub(project_name) or 'pages'}.pdf"
	frappe.local.response.filecontent = get_pdf(html)
	frappe.local.response.type = "download"
