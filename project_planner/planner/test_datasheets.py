import frappe
from frappe.tests import UnitTestCase

from project_planner.planner.datasheets import SOURCES, check_definition, shown_columns, source_filters


class TestDatasheets(UnitTestCase):
	def test_only_listed_sources_are_accepted(self):
		with self.assertRaises(frappe.ValidationError):
			check_definition("Sales Invoice", [], [])

	def test_only_listed_columns_are_accepted(self):
		with self.assertRaises(frappe.ValidationError):
			check_definition("Own table", ["item", "password"], [])
		check_definition("Own table", ["item", "qty"], [])

	def test_filters_need_three_parts_and_an_allowed_field_and_operator(self):
		with self.assertRaises(frappe.ValidationError):
			check_definition("Task", [], [["type", "="]])
		with self.assertRaises(frappe.ValidationError):
			check_definition("Task", [], [["owner", "=", "x"]])
		with self.assertRaises(frappe.ValidationError):
			check_definition("Task", [], [["type", "between", "x"]])
		check_definition("Task", [], [["type", "in", ["Crew Call"]]])

	def test_empty_columns_show_the_source_defaults(self):
		doc = frappe._dict(source="Own table", columns="[]")
		self.assertEqual(shown_columns(doc), SOURCES["Own table"]["fields"])

	def test_own_rows_are_pinned_to_the_datasheet_and_tasks_to_the_project(self):
		own = frappe._dict(name="DS-1", source="Own table", project="P1")
		tasks = frappe._dict(name="DS-2", source="Task", project="P1")
		self.assertEqual(source_filters(own), [["datasheet", "=", "DS-1"]])
		self.assertEqual(source_filters(tasks), [["project", "=", "P1"]])
