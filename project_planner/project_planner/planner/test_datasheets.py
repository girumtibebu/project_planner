import frappe
from frappe.tests import UnitTestCase

from project_planner.planner.datasheets import SOURCES, check_definition, shown_columns, source_filters


class TestDatasheets(UnitTestCase):
	def test_only_listed_sources_are_accepted(self):
		with self.assertRaises(frappe.ValidationError):
			check_definition("Sales Invoice", [], [])

	def test_only_listed_columns_are_accepted(self):
		with self.assertRaises(frappe.ValidationError):
			check_definition("Planner List Line", ["item", "password"], [])
		check_definition("Planner List Line", ["item", "qty"], [])

	def test_filters_need_three_parts_and_an_allowed_field_and_operator(self):
		with self.assertRaises(frappe.ValidationError):
			check_definition("Task", [], [["type", "="]])
		with self.assertRaises(frappe.ValidationError):
			check_definition("Task", [], [["owner", "=", "x"]])
		with self.assertRaises(frappe.ValidationError):
			check_definition("Task", [], [["type", "between", "x"]])
		check_definition("Task", [], [["type", "in", ["Crew Call"]]])

	def test_empty_columns_show_the_source_defaults(self):
		doc = frappe._dict(source="Planner List Line", columns="[]")
		self.assertEqual(shown_columns(doc), SOURCES["Planner List Line"]["fields"])

	def test_a_list_datasheet_is_pinned_to_its_page_and_a_task_one_to_its_project(self):
		lines = frappe._dict(source="Planner List Line", page="PAGE-1", project="P1")
		tasks = frappe._dict(source="Task", page=None, project="P1")
		self.assertEqual(source_filters(lines), [["page", "=", "PAGE-1"]])
		self.assertEqual(source_filters(tasks), [["project", "=", "P1"]])
