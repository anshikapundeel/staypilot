import re
import secrets
from datetime import date, timedelta
from django.db import transaction
from django.db.models import Q
from django.urls import path
from django.utils import timezone
from rest_framework import serializers as s
from rest_framework.authentication import BasicAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from .models import Hotel, Room, Booking

class Stay(s.Serializer):
    checkin = s.DateField()
    checkout = s.DateField()
    guests = s.IntegerField(min_value=1, max_value=8)
    def validate(self, d):
        if d["checkin"] < date.today() or not 0 < (d["checkout"] - d["checkin"]).days <= 30:
            raise s.ValidationError("Choose future dates, 1 to 30 nights.")
        return d

class Hold(Stay):
    key = s.UUIDField()
    room = s.IntegerField()
    guest = s.CharField(max_length=80)
    email = s.EmailField()

def free(room, start, end):
    live = list(Booking.objects.filter(Q(status="confirmed") | Q(status="pending", expires__gt=timezone.now()),
                                       room=room, checkin__lt=end, checkout__gt=start))
    nights = (start + timedelta(i) for i in range((end - start).days))
    return room.quantity - max(sum(b.checkin <= n < b.checkout for b in live) for n in nights)

def search(d, city="", max_price=None, amenities=()):
    nights, out = (d["checkout"] - d["checkin"]).days, []
    for h in Hotel.objects.prefetch_related("rooms"):
        if (city and h.city.lower() != city.lower()) or not set(amenities) <= set(h.amenities):
            continue
        rooms = [{"id": r.id, "name": r.name, "rate": r.rate, "total": r.rate * nights} for r in h.rooms.all()
                 if r.sleeps >= d["guests"] and (max_price is None or r.rate <= max_price) and free(r, d["checkin"], d["checkout"]) > 0]
        if rooms:
            out.append({"id": h.id, "name": h.name, "city": h.city, "lat": h.lat, "lng": h.lng, "amenities": h.amenities,
                        "rooms": rooms, "from": min(r["rate"] for r in rooms)})
    return sorted(out, key=lambda h: h["from"])

def valid(cls, data):
    x = cls(data=data)
    x.is_valid(raise_exception=True)
    return x.validated_data

@api_view(["GET"])
def hotels(req):
    q = req.query_params
    price = q.get("max_price", "")
    out = search(valid(Stay, q), q.get("city", ""), int(price) if price.isdecimal() else None, q.getlist("amenity"))
    return Response(out[::-1] if q.get("sort") == "desc" else out)

def show(b):
    status = "expired" if b.status == "pending" and b.expires <= timezone.now() else b.status
    return {"reference": b.reference, "hotel": b.room.hotel.name, "room": b.room.name, "checkin": b.checkin,
            "checkout": b.checkout, "total": b.total, "status": status, "payment": b.payment}

@api_view(["POST"])
def hold(req):
    d = valid(Hold, req.data)
    with transaction.atomic():
        # Row lock serialises competing holds for this room type (PostgreSQL).
        room = Room.objects.select_for_update().filter(pk=d["room"]).first()
        old = Booking.objects.filter(key=d["key"]).first()
        if old:
            same = (old.room_id, old.checkin, old.checkout, old.email) == (d["room"], d["checkin"], d["checkout"], d["email"])
            return Response(show(old) if same else {"error": "Key already used"}, 200 if same else 409)
        if not room or room.sleeps < d["guests"] or free(room, d["checkin"], d["checkout"]) < 1:
            return Response({"error": "That room is no longer available."}, 409)
        b = Booking.objects.create(reference="SP-" + secrets.token_hex(5).upper(), key=d["key"], room=room,
                                   checkin=d["checkin"], checkout=d["checkout"], guest=d["guest"], email=d["email"],
                                   total=room.rate * (d["checkout"] - d["checkin"]).days,
                                   expires=timezone.now() + timedelta(minutes=10))
    return Response(show(b), 201)

@api_view(["POST"])
def pay(req, reference):
    """Simulated provider only. Repeat calls return the first outcome."""
    outcome = req.data.get("outcome")
    if outcome not in ("success", "failure"):
        return Response({"error": "outcome must be success or failure"}, 400)
    with transaction.atomic():
        b = Booking.objects.select_for_update().filter(reference=reference).first()
        if not b:
            return Response({"error": "Not found"}, 404)
        if b.status == "pending":
            if b.expires <= timezone.now():
                return Response({"error": "Hold expired. Search again."}, 409)
            ok = outcome == "success"
            b.status, b.payment = ("confirmed", "paid") if ok else ("failed", "failed")
            b.save()
    return Response(show(b))

@api_view(["GET"])
@authentication_classes([BasicAuthentication])
@permission_classes([IsAdminUser])
def staff(req):
    return Response([show(b) for b in Booking.objects.select_related("room__hotel").order_by("-id")[:100]])

@api_view(["POST"])
def plan(req):
    d, text = valid(Stay, req.data), str(req.data.get("text", ""))[:300].lower()
    words = {"one": 1, "two": 2, "three": 3, "four": 4}
    n = re.search(r"\b(\d|one|two|three|four) (adult|guest|people)", text)
    if n:
        d["guests"] = words.get(n[1]) or int(n[1])
    city = next((c for c in ("lisbon", "kyoto", "oaxaca") if c in text), "")
    if not city:
        return Response({"hotels": [], "message": "Name a destination: Lisbon, Kyoto or Oaxaca."})
    p = re.search(r"(?:under|below|max) *\$? *(\d+)", text)
    limit = int(p[1]) - (0 if "max" in p[0] else 1) if p else None
    wants = [a for a in ("quiet", "pool", "breakfast", "wifi") if a in text]
    found = search(d, city, limit, wants)
    msg = f"Local demo mode: {len(found)} match(es) in {city.title()} for {d['guests']} guest(s). Only price, guests, city, quiet, pool, breakfast and wifi are understood."
    if not found:
        relax = [name for name, args in (("the price limit", (None, wants)), ("the amenities", (limit, []))) if search(d, city, *args)]
        msg = "No match. " + (f"Try relaxing {' or '.join(relax)}." if relax else "Try other dates, fewer guests, or both price and amenities.")
    return Response({"hotels": found, "message": msg})

urlpatterns = [path("api/hotels", hotels), path("api/bookings", hold), path("api/bookings/<str:reference>/pay", pay),
               path("api/staff/bookings", staff), path("api/plan", plan)]
