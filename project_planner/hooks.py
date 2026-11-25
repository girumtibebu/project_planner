app_name = "project_planner"
app_title = "Project Planner"
app_publisher = "Tamirat Ayalew ( Bini )"
app_description = "Plane-style planner on ERPNext Projects, made for Eternal Media"
app_email = "binitechnology@gmail.com"
app_license = "mit"

required_apps = ["erpnext"]

# The apps page lists it with its logo and title, as the rental app does
add_to_apps_screen = [
	{
		"name": "project_planner",
		"logo": "/assets/project_planner/images/project-planner.svg",
		"title": "Project Planner",
		"route": "/project-planner",
	}
]

# Installation / Uninstallation
after_install = "project_planner.install.after_install"
after_migrate = "project_planner.install.after_migrate"
before_uninstall = "project_planner.install.before_uninstall"

# Custom JS on desk doctypes
doctype_js = {
    "Project": "public/js/project_button.js",
    "Task": ["public/js/task_list.js", "public/js/task_planner.js"],
}

# the planner SPA: /project-planner/<project>/...
website_route_rules = [
    {"from_route": "/project-planner", "to_route": "project_planner"},
    {"from_route": "/project-planner/<path:app_path>", "to_route": "project_planner"},
]

doc_events = {
	"Task": {
		"before_validate": "project_planner.planner.work_items.before_validate_task",
		"before_insert": "project_planner.planner.work_items.before_insert_task",
		"before_save": ["project_planner.task_hooks.sync_assigned_to_from_assign"],
		"after_insert": "project_planner.planner.live.notify_change",
		"on_update": "project_planner.planner.live.notify_change",
		"on_trash": "project_planner.planner.live.notify_change",
	},
	"Project": {
		"validate": "project_planner.planner.work_items.validate_project",
		"on_update": "project_planner.planner.notify.on_project_update",
	},
	# live project data: every page, view and list row change reaches the others' screens
	"Planner Page": {"after_insert": "project_planner.planner.live.notify_change", "on_update": "project_planner.planner.live.notify_change", "on_trash": "project_planner.planner.live.notify_change"},
	"Planner View": {"after_insert": "project_planner.planner.live.notify_change", "on_update": "project_planner.planner.live.notify_change", "on_trash": "project_planner.planner.live.notify_change"},
	"Planner List Line": {"after_insert": "project_planner.planner.live.notify_line_change", "on_update": "project_planner.planner.live.notify_line_change", "on_trash": "project_planner.planner.live.notify_line_change"},
	# the rental app's warehouse request (only on a site with rental_management)
	"Item Request": {"on_update": "project_planner.planner.requests.on_request_update"},
}

has_permission = {
    "Planner Page": "project_planner.project_planner.doctype.planner_page.planner_page.has_permission",
    "Planner View": "project_planner.project_planner.doctype.planner_view.planner_view.has_permission",
    "Planner List Line": "project_planner.project_planner.doctype.planner_list_line.planner_list_line.has_permission",
}

permission_query_conditions = {
    "Planner View": "project_planner.project_planner.doctype.planner_view.planner_view.get_permission_query_conditions",
}

# Fixtures: export print formats with the app
fixtures = [
    {
        "dt": "Print Format",
        "filters": [["name", "in", ["Event Brief", "Action Plan", "Event Debrief"]]],
    }
]
