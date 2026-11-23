import frappe

from project_planner.planner.datasheets import validate_definition
from project_planner.planner.requests import on_page_deleted


class PlannerDatasheet(frappe.model.document.Document):
	def validate(self):
		validate_definition(self)

	def on_trash(self):
		on_page_deleted(self)  # a sent table leaves the warehouse request with it
