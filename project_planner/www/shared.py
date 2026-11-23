import frappe

from project_planner.planner.share import get_shared


def get_context(context):
	context.no_cache = 1
	context.show_sidebar = False
	context.shared = get_shared(frappe.form_dict.get("t"))
