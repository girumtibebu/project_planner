"""Event schedule: time schedule, equipment schedule, the On switch, sending and updating, the team text and the calendar file.

Run: bench --site <site> run-tests --module project_planner.planner.test_schedule
"""

import json

import frappe
from frappe.tests import IntegrationTestCase

from project_planner.planner import notify, schedule
from project_planner.planner.test_planner import make_project

NAME = "_Schedule Test"
TIME = [
	{"event_activity": "Setup Day", "from_datetime": "2026-12-11T08:00", "to_datetime": "2026-12-11T12:00", "remark": "Truss first"},
	{"event_activity": "Event Day", "from_datetime": "2026-12-12T17:30", "to_datetime": "2026-12-12T22:00", "remark": ""},
]
EQUIPMENT = [{"equipment_bundle": "Stage truss 6m", "quantity": 4, "remark": "Reserved"}]


class TestSchedule(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.project = make_project(NAME).name

	def save(self, time=TIME, equipment=EQUIPMENT, note="", title="Gala", location="Hall A", on=1):
		return schedule.save_schedule(self.project, json.dumps(time), json.dumps(equipment), note, title, location, on)

	def test_save_then_read_back_in_time_order(self):
		data = self.save(time=list(reversed(TIME)), note="Bring spare cables")
		self.assertEqual([r["event_activity"] for r in data["time"]], ["Setup Day", "Event Day"])
		self.assertEqual(data["equipment"][0]["equipment_bundle"], "Stage truss 6m")
		self.assertEqual(data["note"], "Bring spare cables")
		self.assertEqual((data["title"], data["location"], data["on"]), ("Gala", "Hall A", True))

	def test_any_text_is_an_activity(self):
		data = self.save(time=[dict(TIME[0], event_activity="Load-in, then sound check")])
		self.assertEqual(data["time"][0]["event_activity"], "Load-in, then sound check")

	def test_half_filled_rows_save_but_sending_checks_every_row(self):
		draft = {"event_activity": "", "from_datetime": "", "to_datetime": "", "remark": ""}
		data = self.save(time=TIME + [draft], equipment=EQUIPMENT + [{"equipment_bundle": "", "quantity": 1, "remark": ""}])
		self.assertEqual((len(data["time"]), len(data["equipment"])), (3, 2))
		with self.assertRaises(frappe.ValidationError):
			schedule.send_schedule(self.project)
		self.save(time=TIME + [dict(draft, event_activity="Dry Run", from_datetime="2026-12-11T13:00", to_datetime="2026-12-11T14:00")])
		with self.assertRaises(frappe.ValidationError):
			self.save(time=[dict(TIME[0], to_datetime="2026-12-11T07:00")])
			schedule.send_schedule(self.project)

	def test_first_send_then_update_after_a_change(self):
		self.save()
		data = schedule.send_schedule(self.project)
		self.assertIsNotNone(data["sent_at"])
		self.assertFalse(data["changed"])
		data = self.save(note="Doors moved to 18:00")
		self.assertTrue(data["changed"])
		data = schedule.send_schedule(self.project)
		self.assertFalse(data["changed"])

	def test_cannot_send_while_off(self):
		self.save(on=0)
		with self.assertRaises(frappe.ValidationError):
			schedule.send_schedule(self.project)

	def test_alert_follows_the_project_update_sample(self):
		self.save(note="")
		text = notify.refresh(self.project, headline="New Project Schedule")
		self.assertTrue(text.startswith("New Project Schedule\n\nProject:"))
		self.assertIn("Project: _Schedule Test\nLocation: Hall A", text)  # the location sits under the project
		self.assertIn("ITEM DETAILS:\n•  Stage truss 6m: 4", text)
		self.assertIn("PROJECT TIMELINE:\n•  Setup Day: 11 Dec 2026, 08:00 to 11 Dec 2026, 12:00", text)
		html = frappe.db.get_value("Project", self.project, "ep_notify_html")
		self.assertIn("<b>PROJECT TIMELINE:</b>", html)
		self.assertNotIn("<p>", html)

	def test_calendar_file_has_one_event_per_time_row(self):
		self.save()
		schedule.schedule_ics(self.project)
		text = frappe.local.response["filecontent"]
		self.assertEqual(text.count("BEGIN:VEVENT"), 2)
		self.assertIn("DTSTART:20261211T080000", text)
		self.assertIn("SUMMARY:Setup Day", text)
