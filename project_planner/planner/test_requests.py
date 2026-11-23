"""Sending item lists to the warehouse's Item Request (needs the rental app).

Run: bench --site <site> run-tests --module project_planner.planner.test_requests
"""

import json
import unittest

import frappe
from frappe.tests import IntegrationTestCase

from project_planner.planner import parts, request_notify, requests
from project_planner.planner.test_planner import TYPE, make_project

NAME = "_Requests Test"


@unittest.skipUnless(requests.enabled(), "rental_management is not installed")
class TestRequests(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_project("_Parts Setup")  # the test project type and its states

	def setUp(self):
		for name in frappe.get_all("Project", filters={"project_name": NAME}, pluck="name"):
			frappe.db.delete(requests.REQUEST, {"reference_name": name})
			frappe.db.delete("Planner Notice", {"project": name})
			for page in frappe.get_all("Planner Page", filters={"project": name}, pluck="name"):
				frappe.db.delete("Planner List Line", {"page": page})
			frappe.db.delete("Planner Page", {"project": name})
			frappe.delete_doc("Project", name, force=True)
		self.project = parts.create_project(json.dumps({"project_name": NAME, "project_type": TYPE}), parts=json.dumps(["list:Audio BOM", "list:Video BOM"]))["name"]
		self.audio, self.video = (frappe.db.get_value("Planner Page", {"project": self.project, "list_template": t}) for t in ("Audio BOM", "Video BOM"))

	def line(self, page, item, qty, unit="pcs"):
		return frappe.get_doc({"doctype": "Planner List Line", "page": page, "item": item, "qty": qty, "unit": unit}).insert()

	def request(self):
		name = requests.open_request(self.project)
		return name and frappe.get_doc(requests.REQUEST, name)

	def answer(self, page, status, reason=None):
		"""The warehouse answers one list."""
		from rental_management.ui.requests import answer

		answer(self.request().name, page, status, reason)
		return self.request()

	def accept_all(self):
		from rental_management.ui.requests import accept_all

		accept_all(self.request().name)

	def notices(self, audience):
		return frappe.get_all("Planner Notice", filters={"project": self.project, "audience": audience}, fields=["title", "text", "payload"], order_by="creation asc")

	def test_send_update_and_answer(self):
		mic = self.line(self.audio, "Wireless mic", 6)
		self.assertIsNone(self.request())  # nothing goes until someone presses send
		self.assertEqual(requests.list_request(self.audio)["sent"], False)
		self.assertRaises(frappe.ValidationError, requests.send_list, self.video)  # an empty list is not sent

		state = requests.send_list(self.audio)  # the first send creates the request
		req = self.request()
		self.assertEqual((req.status, req.version, len(req.sections), [(l.item, l.qty) for l in req.lines]), ("Pending", 1, 1, [("Wireless mic", 6)]))
		self.assertEqual((state["sent"], state["unsent"]), (True, False))
		self.assertEqual(frappe.db.get_value("Planner Page", self.audio, "list_status"), "Sent to warehouse")

		mic.qty = 8  # edits wait in the planner
		mic.save()
		self.assertEqual(self.request().lines[0].qty, 6)
		self.assertTrue(requests.list_request(self.audio)["unsent"])

		self.line(self.video, "LED screen", 30, "sqm")
		requests.send_list(self.video)  # another list: a new version of the same request
		requests.send_list(self.audio)  # the update
		req = self.request()
		self.assertEqual((req.version, [s.title for s in req.sections], [v.summary for v in req.versions]), (3, ["Audio BOM", "Video BOM"], ["1 line", "1 line", "1 changed"]))
		self.assertFalse(req.needs_review)  # nothing was accepted yet, so nothing is marked
		self.assertFalse(requests.list_request(self.audio)["unsent"])

		self.answer(self.audio, "Accepted")  # each list has its own answer
		self.assertEqual(frappe.db.get_value("Planner Page", self.audio, ["list_status"]), "Accepted")
		self.assertEqual(frappe.db.get_value("Planner Page", self.video, "list_status"), "Sent to warehouse")
		self.assertEqual(requests.list_request(self.audio)["section"].status, "Accepted")
		self.assertEqual(self.notices("Team")[-1].title, "✅ Warehouse accepted Audio BOM")
		self.accept_all()

		mic.reload()
		mic.qty = 10
		mic.save()
		hazer = self.line(self.audio, "Hazer", 1)
		requests.send_list(self.audio)
		req = self.request()
		audio = req.sections[0]
		self.assertEqual((req.status, req.needs_review, audio.changed, req.sections[1].changed), ("Pending", 1, 1, 0))
		self.assertEqual({l.item: l.changed for l in req.lines}, {"Wireless mic": 1, "Hazer": 1, "LED screen": 0})
		changed = self.notices("Warehouse")[-1]
		self.assertEqual(changed.title, "✏️ Item request changed")
		self.assertIn("• Wireless mic: 10 pcs", changed.text)
		self.assertNotIn("Video BOM", changed.text)  # an unchanged list is left out

		self.answer(self.audio, "Accepted")
		hazer.delete()
		requests.send_list(self.audio)
		audio = self.request().sections[0]
		self.assertEqual((audio.lines_removed, audio.removed), (1, "Hazer × 1"))  # what was accepted and is gone

		self.assertRaises(frappe.ValidationError, self.answer, self.audio, "Rejected")  # a reason is needed
		self.answer(self.audio, "Rejected", "Mics are booked that week")
		self.assertEqual(frappe.db.get_value("Planner Page", self.audio, "list_status"), "Rejected")
		self.assertEqual(frappe.db.get_value("Planner Page", self.video, "list_status"), "Accepted")  # the other list keeps its answer
		rejected = self.notices("Team")[-1]
		self.assertEqual(rejected.title, "❌ Warehouse rejected Audio BOM")
		self.assertIn("Reason: Mics are booked that week", rejected.text)

		mic.reload()  # the tech team changes the list and sends it again
		mic.qty = 4
		mic.save()
		requests.send_list(self.audio)
		state = requests.list_request(self.audio)
		self.assertEqual((state["section"].status, state["section"].reject_reason), ("Pending", None))
		self.assertEqual(frappe.db.get_value("Planner Page", self.audio, "list_status"), "Sent to warehouse")

	def test_withdraw_and_delete(self):
		self.line(self.audio, "Wireless mic", 6)
		self.line(self.video, "LED screen", 30, "sqm")
		requests.send_list(self.audio)
		requests.send_list(self.video)
		requests.withdraw_list(self.video)
		req = self.request()
		self.assertEqual(([s.title for s in req.sections], req.versions[-1].summary), (["Audio BOM"], "withdrawn"))
		self.assertEqual(frappe.db.get_value("Planner Page", self.video, ["list_status", "sent_at"]), ("Draft", None))

		frappe.delete_doc("Planner Page", self.audio)  # the last list goes: the request is cancelled
		self.assertIsNone(self.request())
		self.assertEqual(frappe.db.get_value(requests.REQUEST, {"reference_name": self.project}, "status"), "Cancelled")
		self.assertEqual(self.notices("Warehouse")[-1].title, "🗑️ Item request withdrawn")

	def test_messages_api(self):
		self.line(self.audio, "Wireless mic", 6)
		requests.send_list(self.audio)
		(msg,) = [m for m in request_notify.messages(audience="Warehouse") if m.project == self.project]
		self.assertEqual((msg.title, msg.payload["event"], msg.payload["version"]), ("📦 New item request", "new", 1))
		self.assertEqual(msg.payload["sections"][0]["lines"][0]["item"], "Wireless mic")
		self.assertIn("Audio BOM: 1 line", msg.text)

	def test_extra_columns_travel_with_the_table(self):
		if not frappe.db.exists("Planner List Type", "_Rigging Kit"):
			frappe.get_doc(
				{
					"doctype": "Planner List Type",
					"type_name": "_Rigging Kit",
					"pickable": 1,
					"columns": [
						{"label": "Load (kg)", "field_type": "Number", "filled_by": "Tech team"},
						{"label": "Shelf", "field_type": "Text", "filled_by": "Warehouse"},
					],
				}
			).insert()
		page = parts.create_list(self.project, list_type="_Rigging Kit")["page"]
		frappe.get_doc({"doctype": "Planner List Line", "page": page, "item": "Chain hoist", "qty": 4, "extra": {"load_kg": 1000, "shelf": "B2"}}).insert()
		requests.send_list(page)

		section = next(s for s in self.request().sections if s.source == page)
		self.assertEqual(frappe.parse_json(section.columns), [{"key": "load_kg", "label": "Load (kg)", "field_type": "Number"}])
		state = requests.list_request(page)
		self.assertEqual(state["lines"][0].extra, {"load_kg": 1000})  # the warehouse's own column stays behind

		from rental_management.ui.requests import accept_all, get_request

		accept_all(self.request().name)
		line = frappe.get_doc("Planner List Line", {"page": page})
		line.extra = {"load_kg": 1250}
		line.save()
		self.assertTrue(requests.list_request(page)["unsent"])  # an extra column edit waits to be sent too
		requests.send_list(page)
		sent = next(s for s in get_request(self.request().name)["sections"] if s["source"] == page)
		self.assertEqual((sent["columns"][0]["label"], sent["lines"][0]["extra"], sent["lines"][0]["changed"]), ("Load (kg)", {"load_kg": 1250}, 1))

	def test_only_internal_items_go_to_the_warehouse(self):
		mic = self.line(self.audio, "Wireless mic", 6)
		rented = frappe.get_doc({"doctype": "Planner List Line", "page": self.audio, "item": "Line array", "qty": 8, "unit": "pcs", "sourcing": "Vendor"}).insert()
		self.assertEqual(mic.sourcing, "Internal")  # the default
		requests.send_list(self.audio)
		self.assertEqual([l.item for l in self.request().lines], ["Wireless mic"])

		rented.sourcing = "Internal"  # we have it after all: a change to send
		rented.save()
		self.assertTrue(requests.list_request(self.audio)["unsent"])
		requests.send_list(self.audio)
		self.assertEqual([l.item for l in self.request().lines], ["Wireless mic", "Line array"])

		for line in (mic, rented):
			line.reload()
			line.sourcing = "Purchase"
			line.save()
		self.assertRaises(frappe.ValidationError, requests.send_list, self.audio)  # nothing for the warehouse to prepare

	def test_datasheet_goes_to_the_warehouse(self):
		sheet = frappe.get_doc({"doctype": "Planner Datasheet", "project": self.project, "title": "Stage sheet", "source": "Own table", "list_type": parts.TECH_BOM}).insert().name
		self.assertTrue(requests.list_request(sheet)["enabled"])  # a datasheet of a pickable type can be sent
		self.assertRaises(frappe.ValidationError, requests.send_list, sheet)  # no rows yet
		frappe.get_doc({"doctype": "Planner List Line", "datasheet": sheet, "item": "Spot light", "qty": 2}).insert()
		requests.send_list(sheet)
		self.assertIn(sheet, [s.source for s in self.request().sections])
		self.assertEqual((requests.list_request(sheet)["sent"], frappe.db.get_value("Planner Datasheet", sheet, "list_status")), (True, "Sent to warehouse"))
		requests.withdraw_list(sheet)
		self.assertEqual(frappe.db.get_value("Planner Datasheet", sheet, ["list_status", "sent_at"]), ("Draft", None))
