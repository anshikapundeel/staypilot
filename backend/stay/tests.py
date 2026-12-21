import base64
import uuid
from datetime import date, timedelta
from django.core.management import call_command
from rest_framework.test import APITestCase
from .models import Booking

class Flow(APITestCase):
    def setUp(self):
        call_command("seed")
        self.dates = {"checkin": str(date.today() + timedelta(7)), "checkout": str(date.today() + timedelta(9)), "guests": 2}
        self.room = self.client.get("/api/hotels", {**self.dates, "city": "Lisbon"}).data[0]["rooms"][-1]

    def hold(self, **extra):
        return self.client.post("/api/bookings", {**self.dates, "room": self.room["id"], "guest": "Sample Guest",
                                "email": "guest@example.com", "key": str(uuid.uuid4()), **extra}, format="json")

    def pay(self, ref, outcome="success"):
        return self.client.post(f"/api/bookings/{ref}/pay", {"outcome": outcome}, format="json").data

    def test_flow_tamper_duplicate_and_staff(self):
        b = self.hold(total=1).data
        self.assertEqual(b["total"], self.room["total"])
        self.assertEqual(self.pay(b["reference"])["status"], "confirmed")
        self.assertEqual(self.pay(b["reference"], "failure")["status"], "confirmed")
        self.assertEqual(self.client.get("/api/staff/bookings").status_code, 401)
        auth = "Basic " + base64.b64encode(b"staff:demo-staff").decode()
        rows = self.client.get("/api/staff/bookings", HTTP_AUTHORIZATION=auth).data
        self.assertEqual([r["reference"] for r in rows], [b["reference"]])

    def test_last_room_then_failure_releases_it(self):
        self.room["id"] = Booking._meta.get_field("room").related_model.objects.filter(quantity=1).first().id
        self.dates["guests"] = 4
        first = self.hold()
        self.assertEqual(first.status_code, 201)
        self.assertEqual(self.hold().status_code, 409)
        self.assertEqual(self.pay(first.data["reference"], "failure")["payment"], "failed")
        self.assertEqual(self.hold().status_code, 201)

    def test_planner_respects_constraints(self):
        r = self.client.post("/api/plan", {**self.dates, "text": "quiet hotel in Lisbon for two adults under $180"}, format="json").data
        self.assertTrue(r["hotels"])
        for h in r["hotels"]:
            self.assertIn("quiet", h["amenities"])
            self.assertTrue(all(x["rate"] < 180 for x in h["rooms"]))
