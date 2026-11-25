"""Project parts: what a project has in its sidebar (brief, item lists, views, debrief).

A part is either a page (brief, debrief), an item list made from a Planner List Template
(e.g. Audio BOM, of the Tech BOM list type) or a view (action plan, run of show, crew call
sheet, logistics) copied from its template into the project. A part is on when its page or
view copy exists. Project.ep_parts records the view parts applied, which marks the project
as set up.

A new project is created from a Planner Template or blank, with the parts ticked.
"""

import frappe
from frappe import _
from frappe.utils import cint, flt

BRIEF_TEMPLATE = "Events tech brief"

# the list type every site starts with, with a list template per department
TECH_BOM = "Tech BOM"
DEPARTMENTS = {"Audio": "🎤", "Video": "📺", "Lighting": "💡", "Rigging": "🪝", "Power": "⚡"}

BRIEF = {"key": "brief", "label": "Brief", "group": "Docs", "kind": "page"}
VIEWS_AND_DEBRIEF = [
	{"key": "action_plan", "label": "Action plan", "group": "Plan", "kind": "view"},
	{"key": "run_of_show", "label": "Run of show", "group": "Schedules", "kind": "view"},
	{"key": "crew_call", "label": "Crew call sheet", "group": "Schedules", "kind": "view"},
	{"key": "logistics", "label": "Logistics", "group": "Schedules", "kind": "view"},
	{"key": "debrief", "label": "Debrief", "group": "Docs", "kind": "page"},
]
VIEW_PARTS = [p["key"] for p in VIEWS_AND_DEBRIEF if p["kind"] == "view"]


def list_key(template):
	return f"list:{template}"


def project_company(project):
	return frappe.db.get_value("Project", project, "company")


def visible(scope, company):
	"""A template set to one company is offered only to that company's projects. No company given: every template."""
	return company is None or not scope or scope == company


def list_company(page=None, datasheet=None):
	"""The company a list's items must come from: a page's template company, or a datasheet's item company."""
	if datasheet:
		return frappe.db.get_value("Planner Datasheet", datasheet, "item_company")
	if not page:
		return None
	template = frappe.db.get_value("Planner Page", page, "list_template")
	return frappe.db.get_value("Planner List Template", template, "show_for_company") if template else None


def suggest_company(page=None, datasheet=None):
	"""The company whose items the item cell suggests: the list's own company, else its project's."""
	if datasheet:
		project = frappe.db.get_value("Planner Datasheet", datasheet, "project")
	else:
		project = frappe.db.get_value("Planner Page", page, "project") if page else None
	return list_company(page, datasheet) or (frappe.db.get_value("Project", project, "company") if project else None)


@frappe.whitelist()
def item_options(page=None, datasheet=None, company=None):
	"""Items for the item cell (the suggested company's), and the company the list must use (blank: any item)."""
	suggested = company or suggest_company(page, datasheet)
	items = []
	if suggested:
		codes = frappe.get_all("Item Default", filters={"company": suggested}, pluck="parent")
		items = frappe.get_all("Item", filters={"name": ["in", codes], "disabled": 0}, fields=["name", "item_name"], order_by="name asc", limit=2000) if codes else []
	return {"company": company or list_company(page, datasheet), "items": items}


def list_parts(company=None):
	"""One part per list template, grouped by list type."""
	return [
		{"key": list_key(t.name), "label": t.name, "group": t.list_type, "kind": "list", "list_type": t.list_type, "section": t.department, "icon": t.icon, "template": t.name}
		for t in frappe.get_all("Planner List Template", fields=["name", "list_type", "department", "icon", "show_for_company"], order_by="creation asc")
		if visible(t.show_for_company, company)
	]


def all_parts(company=None):
	return [BRIEF, *list_parts(company), *VIEWS_AND_DEBRIEF]


def by_key():
	return {p["key"]: p for p in all_parts()}


def page_part(page):
	"""The part a page stands for, if any."""
	if page.page_kind == "Brief":
		return "brief"
	if page.page_kind == "Debrief":
		return "debrief"
	if page.page_kind == "List" and page.list_template:
		return list_key(page.list_template)


def view_parts(project):
	"""The view parts the project has a copy of."""
	return frappe.get_all("Planner View", filters={"project": project, "part": ["in", VIEW_PARTS]}, pluck="part", order_by="sort_order asc")


def enabled_parts(project):
	parts = view_parts(project)
	for page in frappe.get_all("Planner Page", filters={"project": project}, fields=["page_kind", "list_template"]):
		key = page_part(page)
		if key and key not in parts:
			parts.append(key)
	return parts


def check_parts(parts):
	parts = list(dict.fromkeys(parts or []))
	known = by_key()
	unknown = [p for p in parts if p not in known]
	if unknown:
		frappe.throw(_("Unknown parts: {0}").format(", ".join(map(str, unknown))))
	return parts


# ── API ───────────────────────────────────────────────────────────────────────


@frappe.whitelist()
def new_project_options():
	"""What the New project and Set up project dialogs offer."""
	return {
		"templates": frappe.get_all(
			"Planner Template", fields=["name", "template_name", "project_type", "description", "owner"], order_by="template_name asc"
		),
		"project_types": frappe.get_all("Project Type", pluck="name", order_by="name asc"),
		# shortcut: first 1000 clients; a client from a picked sales order is added in the dialog
		"customers": listed("Customer", fields=["name", "customer_name"], filters={"disabled": 0}, order_by="customer_name asc", limit=1000),
	}


@frappe.whitelist()
def search_sales_orders(txt=None):
	"""Submitted sales orders, not closed, with no project yet, matching the number or the client.
	A won order may already be billed before the event, so completed ones count."""
	txt = f"%{(txt or '').strip()}%"
	taken = set(frappe.get_all("Project", filters={"sales_order": ["is", "set"]}, pluck="sales_order"))
	rows = listed(
		"Sales Order",
		filters={"docstatus": 1, "status": ["!=", "Closed"]},
		or_filters=[["name", "like", txt], ["customer_name", "like", txt], ["customer", "like", txt]],
		fields=["name", "customer", "customer_name", "transaction_date", "delivery_date", "status"],
		order_by="transaction_date desc",
		limit=40,
	)
	return [r for r in rows if r.name not in taken][:20]


def listed(doctype, **kwargs):
	"""The rows this user may list, as in the desk; none when they may not list the doctype at all."""
	try:
		return frappe.get_list(doctype, **kwargs)
	except frappe.PermissionError:
		frappe.clear_messages()
		return []


LINE_UNITS = ("pcs", "sqm", "m", "pair", "set", "kit", "lot")


def owner_project(page=None, datasheet=None, ptype="read"):
	"""The project a list page or a datasheet belongs to; the caller must have the permission on it."""
	from project_planner.planner.api import check_project

	if datasheet:
		project = frappe.db.get_value("Planner Datasheet", datasheet, "project")
	else:
		project = frappe.db.get_value("Planner Page", page, "project")
	check_project(project, ptype)
	return project


@frappe.whitelist()
def sales_order_items(page=None, datasheet=None):
	"""The items of the project's sales order, summed per item, to load into an item list."""
	so = frappe.db.get_value("Project", owner_project(page, datasheet), "sales_order")
	if not so:
		return {"sales_order": None, "items": []}
	totals = {}
	rows = frappe.get_all("Sales Order Item", filters={"parent": so, "parenttype": "Sales Order"}, fields=["item_code", "item_name", "qty", "uom"], order_by="idx asc")
	for row in rows:
		if not row.item_code:
			continue
		total = totals.setdefault(row.item_code, {"item_code": row.item_code, "item_name": row.item_name, "qty": 0, "uom": row.uom})
		total["qty"] += flt(row.qty)
	return {"sales_order": so, "items": list(totals.values())}


@frappe.whitelist(methods=["POST"])
def load_sales_order_items(page=None, datasheet=None, items=None):
	"""Add the picked sales order items as lines. Items the list already has are skipped."""
	owner_project(page, datasheet, "write")
	owner = {"datasheet": datasheet} if datasheet else {"page": page}
	have = set(frappe.get_all("Planner List Line", filters=owner, pluck="item"))
	added = 0
	for row in frappe.parse_json(items) or []:
		code = (row.get("item") or "").strip()
		if not code or code in have:
			continue
		frappe.get_doc(
			{
				**owner,
				"doctype": "Planner List Line",
				"item": code,
				"qty": flt(row.get("qty")) or 1,
				"unit": row.get("uom") if row.get("uom") in LINE_UNITS else "pcs",
				"sourcing": "Internal",
				"sort_order": frappe.db.count("Planner List Line", owner),
			}
		).insert()
		have.add(code)
		added += 1
	return {"added": added}


@frappe.whitelist(methods=["POST"])
def create_project(data, template=None, parts=None):
	"""Create a project from a saved board (template), from a list of parts, or blank."""
	from project_planner.planner import boards

	frappe.has_permission("Project", "create", throw=True)
	data = frappe.parse_json(data) or {}
	name = (data.get("project_name") or "").strip()
	if not name:
		frappe.throw(_("Give the project a name."))
	board = boards.template_board(template) if template else {"parts": check_parts(frappe.parse_json(parts))}

	sales_order = data.get("sales_order") or None
	if sales_order and not listed("Sales Order", filters={"name": sales_order, "docstatus": 1}, limit=1):
		frappe.throw(_("Sales order {0} not found").format(sales_order), frappe.PermissionError)
	project = frappe.get_doc(
		{
			"doctype": "Project",
			"project_name": name,
			"project_type": data.get("project_type") or None,
			"expected_start_date": data.get("expected_start_date") or None,
			"expected_end_date": data.get("expected_end_date") or None,
			"customer": data.get("customer") or (frappe.db.get_value("Sales Order", sales_order, "customer") if sales_order else None),
			"sales_order": sales_order,
			"company": frappe.db.get_value("Sales Order", sales_order, "company") if sales_order else (frappe.db.get_value("Planner Template", template, "project_company") if template else None),
			"ep_location": (data.get("location") or "").strip() or None,
		}
	).insert()
	boards.apply(project.name, board)
	if template:
		frappe.db.set_value("Project", project.name, "ep_template", template)
	return {"name": project.name}


@frappe.whitelist(methods=["POST"])
def add_part(project, part):
	"""Add a part to an existing project: create its page, or show its list."""
	from project_planner.planner.api import check_project

	check_project(project, "write")
	(part,) = check_parts([part])
	spec = by_key()[part]
	if part in enabled_parts(project):
		frappe.throw(_("This project already has a {0}.").format(spec["label"]))
	if spec["kind"] == "view":
		return {"part": part, "view": add_views(project, [part])[0]}
	return {"part": part, "page": add_page_part(project, part)}


@frappe.whitelist()
def list_templates(project=None):
	"""What the New list screen offers: per list type, a blank list and the type's templates, for this project's company."""
	company = project_company(project) if project else None
	types = frappe.get_all("Planner List Type", fields=["name", "short_name", "icon", "description"], order_by="creation asc")
	templates = frappe.get_all("Planner List Template", fields=["name", "list_type", "department", "icon", "description", "show_for_company"], order_by="creation asc")
	templates = [x for x in templates if visible(x.show_for_company, company)]
	counts = dict(frappe.db.sql("select parent, count(*) from `tabPlanner List Template Line` group by parent"))
	for t in types:
		t.templates = [{**x, "lines": counts.get(x.name, 0)} for x in templates if x.list_type == t.name]
	return types


@frappe.whitelist(methods=["POST"])
def create_list(project, template=None, list_type=None, title=None):
	"""A new item list in the project: from a template, with its starter lines, or blank of a list type.
	A project may have several lists from one template (e.g. an Audio BOM per stage)."""
	from project_planner.planner.api import check_project

	check_project(project, "write")
	return {"page": new_list(project, template=template, list_type=list_type, title=title)}


@frappe.whitelist(methods=["POST"])
def set_line_value(line, key, value=None):
	"""Set one extra column of a list line. Merged here, so two quick edits of one line both stay."""
	doc = frappe.get_doc("Planner List Line", line)
	doc.check_permission("write")
	values = frappe.parse_json(doc.extra or "{}") or {}
	values[key] = value
	doc.extra = values
	doc.save()
	return {"extra": doc.extra, "tech_modified": doc.tech_modified}


# ── helpers ───────────────────────────────────────────────────────────────────


def add_type_views(project):
	"""Copy the project type's own view templates (saved with "keep it as a template"), as new projects of the type get them."""
	from project_planner.planner import lists

	project_type = frappe.db.get_value("Project", project, "project_type")
	if not project_type:
		return
	have = set(frappe.get_all("Planner View", filters={"project": project}, pluck="title"))
	for t in frappe.get_all("Planner View", filters={"project_type": project_type, "project": ["is", "not set"], "part": ["is", "not set"]}, fields=["name", "title"]):
		if t.title not in have:
			lists.copy_view(project, t.name)


def add_views(project, parts):
	"""Copy the templates of these view parts into the project, skipping those it has. Marks it set up."""
	from project_planner.planner import lists

	have = set(view_parts(project))
	project_type = frappe.db.get_value("Project", project, "project_type")
	made = []
	for part in dict.fromkeys(p for p in parts if p in VIEW_PARTS and p not in have):
		if template := lists.view_template(part, project_type):
			made.append(lists.copy_view(project, template))
	applied = frappe.parse_json(frappe.db.get_value("Project", project, "ep_parts") or "[]") or []
	frappe.db.set_value("Project", project, "ep_parts", frappe.as_json(list(dict.fromkeys([*applied, *parts])), indent=None))
	return made


def add_page_part(project, part):
	from project_planner.planner.api import create_page

	spec = by_key()[part]
	if spec["kind"] == "list":
		return new_list(project, template=spec["template"])
	if part == "brief":
		template = BRIEF_TEMPLATE if frappe.db.exists("Event Brief Template", BRIEF_TEMPLATE) else None
		return create_page(project, title=_("Event brief"), template=template, page_kind="Brief")["name"]
	template = frappe.db.get_value("Event Brief Template", {"kind": "debrief", "is_active": 1})
	return create_page(project, title=_("Debrief"), template=template, page_kind="Debrief")["name"]


def new_list(project, template=None, list_type=None, title=None):
	tpl = frappe.get_doc("Planner List Template", template) if template else None
	if tpl and tpl.show_for_company and project_company(project) != tpl.show_for_company:
		frappe.throw(_("{0} is only for {1} projects.").format(tpl.template_name, tpl.show_for_company))
	list_type = tpl.list_type if tpl else list_type
	if not list_type or not frappe.db.exists("Planner List Type", list_type):
		frappe.throw(_("Pick a list template or a list type."))
	short_name, type_icon = frappe.db.get_value("Planner List Type", list_type, ["short_name", "icon"])
	page = frappe.get_doc(
		{
			"doctype": "Planner Page",
			"project": project,
			"title": (title or "").strip() or (tpl.template_name if tpl else short_name or list_type),
			"icon": (tpl and tpl.icon) or type_icon,
			"page_kind": "List",
			"list_type": list_type,
			"list_template": tpl and tpl.name,
			"list_section": tpl and tpl.department,
			"page_category": tpl and tpl.page_category,
			"list_status": "Draft",
			"content": (tpl and tpl.content) or "",
			"sort_order": cint(frappe.db.count("Planner Page", {"project": project})),
		}
	).insert()
	for i, line in enumerate(tpl.lines if tpl else []):
		frappe.get_doc(
			{"doctype": "Planner List Line", "page": page.name, "sort_order": i, "item": line.item, "qty": line.qty, "unit": line.unit, "sourcing": line.sourcing, "note": line.note, "extra": line.extra}
		).insert()
	return page.name


# the page text under a tech BOM's tables; the team edits or deletes it per list
BOM_TEXT = (
	"<h2>Notes</h2><p>Anything the crew should know about this list.</p>"
	"<h3>Load-in and spares</h3><ul><li><p></p></li></ul>"
	"<h3>Open questions</h3><ul data-type=\"taskList\"><li data-type=\"taskItem\" data-checked=\"false\"><p></p></li></ul>"
)


STARTER_TEMPLATES = [
	(
		"Small rental",
		"Rental only: a short brief, the tech BOMs it needs and the delivery run.",
		["brief", *(list_key(f"{d} BOM") for d in ("Audio", "Lighting", "Power")), "logistics"],
	),
	("Full event", "A produced event: brief, every tech BOM, action plan, schedules and debrief.", None),  # every part
]


def ensure_list_types():
	"""The Tech BOM list type, with a list template per department, on a fresh site."""
	if frappe.db.exists("Planner List Type", TECH_BOM):
		return
	frappe.get_doc(
		{
			"doctype": "Planner List Type",
			"type_name": TECH_BOM,
			"short_name": "BOM",
			"icon": "📦",
			"pickable": 1,
			"description": "What each tech department needs from the warehouse.",
		}
	).insert(ignore_permissions=True)
	for department, icon in DEPARTMENTS.items():
		frappe.get_doc(
			{"doctype": "Planner List Template", "template_name": f"{department} BOM", "list_type": TECH_BOM, "department": department, "icon": icon, "content": BOM_TEXT}
		).insert(ignore_permissions=True)


def ensure_starter_templates():
	"""Two starting points on a fresh site; after that, templates are the users' own."""
	if frappe.db.count("Planner Template"):
		return
	project_type = "Event" if frappe.db.exists("Project Type", "Event") else None
	ensure_list_types()
	for name, description, keys in STARTER_TEMPLATES:
		keys = keys or [p["key"] for p in all_parts()]
		frappe.get_doc(
			{"doctype": "Planner Template", "template_name": name, "project_type": project_type, "description": description, "parts": frappe.as_json(keys, indent=None)}
		).insert(ignore_permissions=True)


PAGE_CATEGORIES = [
	("Brief & scope", "📝", "The brief, the scope lock and the approvals."),
	("Change control", "🔁", "Change requests and what they cost."),
	("Risk & safety", "⚠️", "Risk assessment and the crisis contacts."),
	("Debrief & closing", "✅", "Post-event report and reconciliation."),
	("Notes", "🗒️", "Everything else."),
]


def ensure_page_categories():
	"""The page categories a team starts with; the team adds and renames its own in the desk."""
	for i, (name, icon, description) in enumerate(PAGE_CATEGORIES):
		if not frappe.db.exists("Planner Page Category", name):
			frappe.get_doc({"doctype": "Planner Page Category", "category_name": name, "icon": icon, "sort_order": i * 10, "description": description}).insert(ignore_permissions=True)


def ensure_brief_template():
	if frappe.db.exists("Event Brief Template", BRIEF_TEMPLATE):
		return
	frappe.get_doc(
		{
			"doctype": "Event Brief Template",
			"template_name": BRIEF_TEMPLATE,
			"kind": "brief",
			"category": "Production",
			"is_active": 1,
			"seeded": 1,
			"description": "The producer's brief for the tech team: event facts, the client's items without prices, and notes per department.",
			"content": BRIEF_HTML,
		}
	).insert(ignore_permissions=True)


def _rows(labels):
	return "".join(f"<tr><th>{label}</th><td></td></tr>" for label in labels)


BRIEF_HTML = (
	"<h1>Event overview</h1>"
	"<p>Client, concept, audience and guest count.</p>"
	"<h2>Dates, venue and access</h2>"
	f"<table><tbody>{_rows(['Build day', 'Show day', 'Load-out', 'Venue', 'Site contact', 'Power at venue', 'Access and loading'])}</tbody></table>"
	"<h2>Schedule summary</h2>"
	"<p>Key times: doors, programme start, end of show.</p>"
	"<h2>Commercial BOM and item requests</h2>"
	"<p>What the client bought, without prices. Each department builds its tech BOM from this list.</p>"
	"<table><tbody><tr><th>Item</th><th>Qty</th><th>Unit</th><th>Notes</th></tr>"
	+ "<tr><td></td><td></td><td></td><td></td></tr>" * 3
	+ "</tbody></table>"
	"<h2>Department notes</h2>"
	+ "".join(f"<h3>{d}</h3><p>What {d.lower()} must deliver.</p>" for d in DEPARTMENTS)
)
