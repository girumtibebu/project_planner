import frappe

FIELDS = [
	"ep_time_sec", "ep_time_schedule", "ep_equip_sec", "ep_equipment_schedule",
	"ep_crew_sec", "ep_crew_schedule", "ep_veh_sec", "ep_vehicle_schedule",
]
DOCTYPES = ["Time Schedule", "Equipment Schedule", "Crew Schedule", "Vehicle Schedule"]


def execute():
	"""The classic schedule tables on Project: only the classic app used them."""
	for name in frappe.get_all("Custom Field", filters={"dt": "Project", "fieldname": ["in", FIELDS]}, pluck="name"):
		frappe.delete_doc("Custom Field", name, force=True, ignore_permissions=True)
	for doctype in DOCTYPES:
		if frappe.db.exists("DocType", doctype):
			frappe.delete_doc("DocType", doctype, force=True, ignore_permissions=True)
