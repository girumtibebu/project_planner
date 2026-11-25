"""Project parts, templates, list types and item list lines.

Run: bench --site <site> run-tests --module project_planner.planner.test_parts
"""

import json

import frappe
from frappe.tests import IntegrationTestCase

from project_planner.planner import api, boards, history, lists, notify, parts
from project_planner.planner.test_planner import TYPE, make_project

NAME = "_Parts Test"


class TestParts(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_project("_Parts Setup")  # makes sure the test project type and its states exist
		lists.ensure_views(TYPE)
		parts.ensure_brief_template()

	def setUp(self):
		for name in frappe.get_all("Project", filters={"project_name": ["in", [NAME, "_Parts Source"]]}, pluck="name"):
			for table in ("Planner Page", "Planner View", "Action Category", "Task"):
				frappe.db.delete(table, {"project": name})
			frappe.delete_doc("Project", name, force=True)

	def create(self, keys=None, template=None, name=NAME):
		data = {"project_name": name, "project_type": TYPE}
		return parts.create_project(json.dumps(data), template=template, parts=json.dumps(keys or []))["name"]

	def view_titles(self, project):
		return {v.title for v in api.get_views(project, TYPE)}

	def test_project_gets_only_the_ticked_parts(self):
		project = self.create(["brief", "list:Audio BOM", "logistics"])
		kinds = {(p.page_kind, p.list_type, p.list_section) for p in frappe.get_all("Planner Page", filters={"project": project}, fields=["page_kind", "list_type", "list_section"])}
		self.assertEqual(kinds, {("Brief", None, None), ("List", "Tech BOM", "Audio")})
		self.assertIn("Logistics", self.view_titles(project))
		self.assertNotIn("Run of show", self.view_titles(project))
		self.assertEqual(set(parts.enabled_parts(project)), {"brief", "list:Audio BOM", "logistics"})

	def test_blank_project_shows_no_lists(self):
		project = self.create([])
		self.assertFalse(self.view_titles(project) & {"Action plan", "Run of show", "Crew call sheet", "Logistics"})

	def test_add_and_delete_a_view(self):
		project = self.create([])
		view = parts.add_part(project, "run_of_show")["view"]
		doc = frappe.get_doc("Planner View", view)
		template = frappe.get_doc("Planner View", {"project_type": TYPE, "part": "run_of_show", "project": ["is", "not set"]})
		self.assertEqual((doc.project, doc.project_type, doc.layout, doc.filters), (project, None, template.layout, template.filters))  # the project's own copy
		self.assertRaises(frappe.ValidationError, parts.add_part, project, "run_of_show")  # one is enough
		doc.delete()  # an ordinary delete; the template and other projects are untouched
		self.assertNotIn("Run of show", self.view_titles(project))
		self.assertTrue(frappe.db.exists("Planner View", template.name))
		self.assertNotIn("run_of_show", parts.enabled_parts(project))  # so Add to project offers it again
		parts.add_part(project, "run_of_show")
		self.assertIn("Run of show", self.view_titles(project))
		page = parts.add_part(project, "list:Power BOM")["page"]
		self.assertEqual(frappe.db.get_value("Planner Page", page, ["list_type", "list_section", "title"]), ("Tech BOM", "Power", "Power BOM"))
		self.assertRaises(frappe.ValidationError, parts.add_part, project, "list:Power BOM")

	def test_a_project_changes_only_its_copy(self):
		first, second = self.create(["logistics"]), self.create(["logistics"], name="_Parts Source")
		mine = next(v for v in api.get_views(first, TYPE) if v.part == "logistics")
		api.save_view(json.dumps({"name": mine.name, "layout": "Kanban"}))
		self.assertEqual([v.layout for v in api.get_views(second, TYPE) if v.part == "logistics"], ["Table"])
		template = frappe.db.get_value("Planner View", {"project_type": TYPE, "part": "logistics", "project": ["is", "not set"]}, "layout")
		self.assertEqual(template, "Table")
		self.assertTrue(all(v.project == first for v in api.get_views(first, TYPE)))  # no template shows in a project

	def test_board_template_round_trip(self):
		source = self.create(["brief", "list:Video BOM", "logistics"], name="_Parts Source")
		cat = frappe.get_doc({"doctype": "Action Category", "project": source, "title": "Pre-production"}).insert()
		parent = api.create_item(source, json.dumps({"subject": "Venue", "ep_action_category": cat.name, "is_group": 1}))
		api.create_item(source, json.dumps({"subject": "Site visit", "parent_task": parent["name"], "exp_end_date": "2031-05-01 10:00:00"}))
		video = frappe.db.get_value("Planner Page", {"project": source, "page_kind": "List"})
		frappe.get_doc({"doctype": "Planner List Line", "page": video, "item": "LED screen", "qty": 30, "unit": "sqm", "note": "4x3 m"}).insert()
		view = frappe.get_doc({"doctype": "Planner View", "project": source, "title": "Board", "layout": "Kanban", "filters": "[]"}).insert()
		boards.set_sidebar_order(source, json.dumps([view.name, video]))

		frappe.db.delete("Planner Template", {"template_name": "_Parts Board"})
		template = boards.save_as_template(source, "_Parts Board", "Test board")
		project = self.create(template=template)

		self.assertEqual(frappe.get_all("Action Category", filters={"project": project}, pluck="title"), ["Pre-production"])
		items = {t.subject: t for t in frappe.get_all("Task", filters={"project": project}, fields=["name", "subject", "parent_task", "ep_action_category", "exp_end_date"])}
		self.assertEqual(items["Site visit"].parent_task, items["Venue"].name)
		self.assertTrue(items["Venue"].ep_action_category)
		self.assertIsNone(items["Site visit"].exp_end_date)  # a checklist: no dates
		new_video = frappe.db.get_value("Planner Page", {"project": project, "page_kind": "List"})
		line = frappe.get_all("Planner List Line", filters={"page": new_video}, fields=["item", "qty", "note"])[0]
		self.assertEqual((line.item, line.qty, line.note), ("LED screen", 30, "4x3 m"))
		new_view = frappe.db.get_value("Planner View", {"project": project, "title": "Board"})
		self.assertEqual(boards.sidebar(project)["order"], [new_view, new_video])
		self.assertIn("Logistics", self.view_titles(project))

		# replace the template's content from another project; its title stays, the description changes
		frappe.get_doc({"doctype": "Action Category", "project": project, "title": "Show day"}).insert()
		self.assertEqual(boards.save_as_template(project, replace=template, description="Second take"), template)
		self.assertEqual(frappe.db.get_value("Planner Template", template, "description"), "Second take")
		self.assertEqual({c["title"] for c in boards.template_board(template)["categories"]}, {"Pre-production", "Show day"})
		self.assertEqual(frappe.db.count("Planner Template", {"template_name": "_Parts Board"}), 1)
		boards.delete_template(template)
		self.assertFalse(frappe.db.exists("Planner Template", template))
		self.assertTrue(frappe.db.exists("Project", project))  # projects made from it stay

	def test_desk_project_is_set_up_once(self):
		project = frappe.get_doc({"doctype": "Project", "project_name": NAME, "project_type": TYPE}).insert().name
		self.assertTrue(api.get_project(project)["needs_setup"])
		boards.setup_project(project)  # keep as it is
		self.assertFalse(api.get_project(project)["needs_setup"])
		self.assertTrue({"Action plan", "Logistics"} <= self.view_titles(project))
		self.assertRaises(frappe.ValidationError, boards.setup_project, project)

	def test_project_with_content_is_not_offered_setup(self):
		project = frappe.get_doc({"doctype": "Project", "project_name": NAME, "project_type": TYPE}).insert().name
		frappe.get_doc({"doctype": "Planner Page", "project": project, "title": "Notes"}).insert()
		self.assertFalse(api.get_project(project)["needs_setup"])
		self.assertRaises(frappe.ValidationError, boards.setup_project, project, None, 1)

	def test_applying_a_board_twice_adds_nothing(self):
		project = self.create(["brief", "list:Audio BOM", "logistics"])
		before = frappe.db.count("Planner Page", {"project": project})
		boards.apply(project, {"parts": ["brief", "list:Audio BOM", "list:Video BOM"]})
		self.assertEqual(frappe.db.count("Planner Page", {"project": project}), before + 1)  # only the new Video BOM
		self.assertIn("Logistics", self.view_titles(project))  # lists it had stay

	def test_new_projects_get_their_types_own_templates(self):
		frappe.db.delete("Planner View", {"title": "_Team board", "project": ["is", "not set"]})
		frappe.get_doc({"doctype": "Planner View", "project_type": TYPE, "title": "_Team board", "layout": "Kanban", "filters": "[]"}).insert()
		self.addCleanup(frappe.db.delete, "Planner View", {"title": "_Team board", "project": ["is", "not set"]})
		project = self.create([])
		self.assertNotIn("_Team board", self.view_titles(project))  # a blank project gets no type views
		project = self.create(["brief"], name=f"_Parts Typed {frappe.generate_hash(length=6)}")
		self.assertIn("_Team board", self.view_titles(project))
		boards.apply(project, {"parts": []})  # applied again: no second copy
		self.assertEqual(frappe.db.count("Planner View", {"project": project, "title": "_Team board"}), 1)

	def test_old_shared_views_become_copies(self):
		from project_planner.patches import views_per_project

		project = make_project(NAME).name  # a planner project from before: no copies, no parts recorded
		frappe.db.set_value("Project", project, {"ep_parts": None, "ep_sidebar": None})
		frappe.db.delete("Planner View", {"project": project})
		frappe.get_doc({"doctype": "Planner Page", "project": project, "title": "Notes"}).insert()
		views_per_project.execute()
		self.assertTrue({"Action plan", "Run of show", "Crew call sheet", "Logistics"} <= self.view_titles(project))
		views_per_project.execute()  # running again adds nothing
		self.assertEqual(len(self.view_titles(project)), frappe.db.count("Planner View", {"project": project}))

	def test_page_history(self):
		# tests skip Frappe's change log unless asked
		project = self.create(["list:Audio BOM"])
		page = frappe.get_doc("Planner Page", {"project": project, "page_kind": "List"})
		line = frappe.get_doc({"doctype": "Planner List Line", "page": page.name, "item": "Wireless mic", "qty": 6, "unit": "pcs"}).insert()
		line.qty = 8
		line.save(ignore_version=False)
		gone = frappe.get_doc({"doctype": "Planner List Line", "page": page.name, "item": "Hazer", "qty": 1}).insert()
		gone.delete()
		page.reload()
		page.content = "<p>one</p>"
		page.save(ignore_version=False)
		page.content = "<p>two</p>"
		page.save(ignore_version=False)
		texts = [e["text"] for e in history.page_history(page.name)]
		self.assertIn("changed the qty of <b>Wireless mic</b> from <b>6</b> to <b>8</b>", texts)
		self.assertIn("removed <b>Hazer</b>", texts)
		self.assertIn("created the page", texts)
		self.assertEqual(texts.count("edited the text"), 1)  # two saves in a row fold into one

	def test_delete_category_keeps_items(self):
		project = self.create([])
		cat = frappe.get_doc({"doctype": "Action Category", "project": project, "title": "Pre-production"}).insert()
		item = api.create_item(project, json.dumps({"subject": "Book venue", "ep_action_category": cat.name}))
		api.delete_category(cat.name)
		self.assertFalse(frappe.db.exists("Action Category", cat.name))
		self.assertIsNone(frappe.db.get_value("Task", item["name"], "ep_action_category"))

	def test_notify_text(self):
		project = self.create(["list:Audio BOM"])
		page = frappe.db.get_value("Planner Page", {"project": project, "page_kind": "List"})
		frappe.get_doc({"doctype": "Planner List Line", "page": page, "item": "Wireless mic", "qty": 6, "unit": "pcs"}).insert()
		text = notify.build_text(project, note="Load-in moved to 7am")
		self.assertTrue(text.startswith("Project Update Alert!\nStatus changed to:"))
		self.assertNotIn("Wireless mic", text)  # planner lists are not part of the alert
		self.assertIn("Load-in moved to 7am", text)
		self.assertIn(f"/project-planner/{project}", text)

	def test_unknown_part_is_refused(self):
		self.assertRaises(frappe.ValidationError, self.create, ["brief", "nope"])

	def test_line_changes_are_dated(self):
		# what "changes not sent" is worked out from
		project = self.create(["list:Video BOM"])
		page = frappe.db.get_value("Planner Page", {"project": project, "page_kind": "List"})
		line = frappe.get_doc({"doctype": "Planner List Line", "page": page, "item": "LED screen", "qty": 30, "unit": "sqm"}).insert()
		self.assertEqual(line.project, project)
		line.db_set("tech_modified", "2020-01-01 00:00:00")
		line.reload()

		line.sort_order = 3  # moving a line is not a change of what is asked for
		line.save()
		self.assertEqual(str(line.tech_modified), "2020-01-01 00:00:00")

		line.qty = 36
		line.save()
		self.assertNotEqual(str(line.tech_modified), "2020-01-01 00:00:00")

		line.delete()
		self.assertTrue(frappe.db.get_value("Planner Page", page, "lines_removed_at"))

	def test_create_item_in_project_without_states(self):
		# no project type: the planner shows ERPNext statuses as states named "status:…"
		project = parts.create_project(json.dumps({"project_name": NAME}))["name"]
		item = api.create_item(project, json.dumps({"subject": "Check", "ep_state": "status:Working"}))
		self.assertEqual(frappe.db.get_value("Task", item["name"], "status"), "Working")

	def test_company_templates_only_for_their_company(self):
		self.assertTrue(parts.visible(None, "EMC Dev"))  # no company set: every project
		self.assertTrue(parts.visible("", "EMC Dev"))
		self.assertTrue(parts.visible("EMC Dev", "EMC Dev"))
		self.assertFalse(parts.visible("Alter Styling and Decor", "EMC Dev"))
		self.assertTrue(parts.visible("Alter Styling and Decor", None))  # no project given

	def test_company_list_takes_only_its_companys_items(self):
		if not frappe.db.exists("Planner List Type", "_Catering"):
			frappe.get_doc({"doctype": "Planner List Type", "type_name": "_Catering", "icon": "🍽️"}).insert()
		frappe.get_doc({"doctype": "Planner List Template", "template_name": "_Company BOM", "list_type": "_Catering", "show_for_company": "EMC Dev"}).insert()
		self.addCleanup(frappe.delete_doc, "Planner List Template", "_Company BOM", force=True)
		frappe.get_doc({"doctype": "Item", "item_code": "_Company Item", "item_name": "_Company Item", "item_group": "All Item Groups", "stock_uom": "Nos", "item_defaults": [{"company": "EMC Dev"}]}).insert()
		self.addCleanup(frappe.delete_doc, "Item", "_Company Item", force=True)
		project = self.create(["brief"])
		page = parts.create_list(project, template="_Company BOM")["page"]
		self.assertIn("_Company Item", [i["name"] for i in parts.item_options(page)["items"]])
		frappe.get_doc({"doctype": "Planner List Line", "page": page, "item": "_Company Item", "qty": 1}).insert()
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc({"doctype": "Planner List Line", "page": page, "item": "Free text"}).insert()

	def test_lists_from_templates_and_blank(self):
		if not frappe.db.exists("Planner List Type", "_Catering"):
			frappe.get_doc({"doctype": "Planner List Type", "type_name": "_Catering", "icon": "🍽️"}).insert()
		frappe.db.set_value("Planner List Type", "_Catering", "short_name", "Menu")
		if not frappe.db.exists("Planner List Template", "_Buffet"):
			frappe.get_doc(
				{"doctype": "Planner List Template", "template_name": "_Buffet", "list_type": "_Catering", "department": "Kitchen", "content": "<h2>Service notes</h2>", "lines": [{"item": "Chafing dish", "qty": 8, "unit": "pcs"}]}
			).insert()
		self.addCleanup(frappe.delete_doc, "Planner List Template", "_Buffet", force=True)  # else it shows on every project
		self.assertIn("list:_Buffet", {p["key"] for p in parts.all_parts()})
		offered = {t.name: t for t in parts.list_templates()}["_Catering"]
		self.assertEqual([(t["name"], t["lines"]) for t in offered.templates], [("_Buffet", 1)])

		project = self.create(["brief", "list:_Buffet"])  # a project template's list part
		self.assertIn("list:_Buffet", parts.enabled_parts(project))
		second = parts.create_list(project, template="_Buffet", title="Buffet, terrace")["page"]  # a second one is fine
		self.assertEqual(frappe.db.get_value("Planner Page", second, ["list_template", "list_section", "title"]), ("_Buffet", "Kitchen", "Buffet, terrace"))
		self.assertEqual(frappe.get_all("Planner List Line", filters={"page": second}, fields=["item", "qty"]), [{"item": "Chafing dish", "qty": 8}])
		self.assertEqual(frappe.db.get_value("Planner Page", second, "content"), "<h2>Service notes</h2>")  # the template's page text, the list's own copy

		blank = parts.create_list(project, list_type="_Catering")["page"]
		self.assertEqual(frappe.db.get_value("Planner Page", blank, ["page_kind", "list_type", "list_template", "title"]), ("List", "_Catering", None, "Menu"))
		self.assertFalse(frappe.db.exists("Planner List Line", {"page": blank}))
		self.assertRaises(frappe.ValidationError, parts.create_list, project)  # neither a template nor a type
		self.assertRaises(frappe.ValidationError, frappe.delete_doc, "Planner List Type", "_Catering")  # still in use

	def test_extra_columns(self):
		from project_planner.planner import boards

		if frappe.db.exists("Planner List Type", "_Kit"):
			frappe.delete_doc("Planner List Type", "_Kit", force=True)
		frappe.get_doc(
			{
				"doctype": "Planner List Type",
				"type_name": "_Kit",
				"columns": [
					{"label": "Power draw (kW)", "field_type": "Number", "filled_by": "Tech team"},
					{"label": "Case", "field_type": "Select", "options": "Flight case\nBox", "filled_by": "Warehouse"},
				],
			}
		).insert()
		self.assertEqual(frappe.get_all("Planner List Column", filters={"parent": "_Kit"}, pluck="key", order_by="idx"), ["power_draw_kw", "case"])
		self.assertRaises(frappe.ValidationError, frappe.get_doc({"doctype": "Planner List Type", "type_name": "_Kit2", "columns": [{"label": "Qty"}]}).insert)

		project = self.create(["brief"])
		page = parts.create_list(project, list_type="_Kit")["page"]
		line = frappe.get_doc({"doctype": "Planner List Line", "page": page, "item": "Amp", "extra": {"power_draw_kw": "1.5", "nope": 1}}).insert()
		self.assertEqual(frappe.parse_json(line.extra), {"power_draw_kw": 1.5})  # typed, unknown keys dropped

		line.db_set("tech_modified", "2020-01-01 00:00:00")
		line.reload()
		line.extra = {"power_draw_kw": 1.5, "case": "Box"}
		line.save()
		self.assertEqual(str(line.tech_modified), "2020-01-01 00:00:00")  # a warehouse column is not a tech change
		line.extra = {"power_draw_kw": 2, "case": "Box"}
		line.save()
		self.assertNotEqual(str(line.tech_modified), "2020-01-01 00:00:00")
		line.extra = {"case": "Crate"}
		self.assertRaises(frappe.ValidationError, line.save)

		parts.set_line_value(line.name, "case", "Flight case")  # merged with the other values, not replacing them
		self.assertEqual(frappe.parse_json(frappe.db.get_value("Planner List Line", line.name, "extra")), {"power_draw_kw": 2, "case": "Flight case"})

		taken = boards.take(project)
		(kit,) = [p for p in taken["pages"] if p.get("list_type") == "_Kit"]
		self.assertEqual(frappe.parse_json(kit["lines"][0]["extra"]), {"power_draw_kw": 2})  # the warehouse's values stay behind

	def test_old_template_parts_map_to_lists(self):
		from project_planner.patches.bom_to_lists import part_key

		from project_planner.patches.list_templates import part_keys

		old = [part_key(k) for k in ["brief", "boq_audio", "logistics"]]
		self.assertEqual(old, ["brief", "list:Tech BOM:Audio", "logistics"])
		self.assertEqual(part_keys([*old, "list:Tech BOM", "list:Video BOM"]), ["brief", "list:Audio BOM", "logistics", "list:Video BOM"])

	def test_boq_lines_need_a_boq_page(self):
		project = self.create(["brief"])
		brief = frappe.db.get_value("Planner Page", {"project": project, "page_kind": "Brief"})
		self.assertRaises(frappe.ValidationError, frappe.get_doc({"doctype": "Planner List Line", "page": brief, "item": "X"}).insert)
