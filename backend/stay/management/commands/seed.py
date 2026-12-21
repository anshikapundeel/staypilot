from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from stay.models import Hotel

class Command(BaseCommand):
    def handle(self, *args, **kw):
        cities = {"Lisbon": (38.714, -9.139), "Kyoto": (35.011, 135.768), "Oaxaca": (17.061, -96.725)}
        for city, (lat, lng) in cities.items():
            for i, (word, extra) in enumerate([("Lantern", ["quiet"]), ("Garden", ["quiet", "breakfast"]), ("Courtyard", ["pool"]), ("Harbor", ["pool", "breakfast"])]):
                h, new = Hotel.objects.get_or_create(name=f"{city} {word} House", defaults={"city": city, "lat": lat + i * .004, "lng": lng + (i % 2) * .006, "amenities": ["wifi", *extra]})
                if new:
                    h.rooms.create(name="Double", sleeps=2, rate=95 + i * 35, quantity=2)
                    h.rooms.create(name="Family suite", sleeps=4, rate=170 + i * 40, quantity=1)
        if not User.objects.filter(username="staff").exists():
            User.objects.create_user("staff", password="demo-staff", is_staff=True)
