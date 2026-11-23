import frappe

from project_planner.planner import lists, parts


def execute():
	"""Views were templates shared by every project of a type, hidden per project. Each project
	in the planner gets its own copies of the ones it showed; the shared ones stay as templates."""
	used = set(frappe.get_all("Planner View", filters={"project": ["is", "set"]}, pluck="project"))
	used |= set(frappe.get_all("Planner Page", pluck="project", distinct=True))
	used |= set(frappe.get_all("Project", filters={"ep_parts": ["is", "set"]}, pluck="name"))
	for p in frappe.get_all("Project", filters={"name": ["in", list(used) or ["-"]]}, fields=["name", "project_type", "ep_parts", "ep_sidebar"]):
		if not p.project_type:
			continue
		stored = frappe.parse_json(p.ep_parts) if p.ep_parts else None
		shown_parts = parts.VIEW_PARTS if stored is None else [x for x in stored if x in parts.VIEW_PARTS]
		sidebar = frappe.parse_json(p.ep_sidebar or "{}") or {}
		hidden = set(sidebar.get("hidden", []))
		own = frappe.get_all("Planner View", filters={"project": p.name}, fields=["part", "title"])
		have_parts = {v.part for v in own if v.part}
		have_titles = {v.title for v in own}
		for t in frappe.get_all("Planner View", filters={"project_type": p.project_type, "project": ["is", "not set"]}, fields=["name", "part", "title"], order_by="sort_order asc"):
			if t.name in hidden or t.title in have_titles:
				continue
			if t.part and (t.part not in shown_parts or t.part in have_parts):
				continue
			lists.copy_view(p.name, t.name)
		if stored is None:
			frappe.db.set_value("Project", p.name, "ep_parts", frappe.as_json(parts.VIEW_PARTS, indent=None), update_modified=False)
		if hidden:
			sidebar.pop("hidden")
			frappe.db.set_value("Project", p.name, "ep_sidebar", frappe.as_json(sidebar, indent=None), update_modified=False)
