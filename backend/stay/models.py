from django.db import models as m

class Hotel(m.Model):
    name = m.CharField(max_length=80, unique=True)
    city = m.CharField(max_length=40)
    lat = m.FloatField()
    lng = m.FloatField()
    amenities = m.JSONField()

class Room(m.Model):
    hotel = m.ForeignKey(Hotel, m.CASCADE, related_name="rooms")
    name = m.CharField(max_length=40)
    sleeps = m.IntegerField()
    rate = m.IntegerField()  # USD per night
    quantity = m.IntegerField()

class Booking(m.Model):
    reference = m.CharField(max_length=16, unique=True)
    key = m.UUIDField(unique=True)
    room = m.ForeignKey(Room, m.PROTECT)
    checkin = m.DateField()
    checkout = m.DateField()
    guest = m.CharField(max_length=80)
    email = m.EmailField()
    total = m.IntegerField()
    status = m.CharField(max_length=10, default="pending")
    payment = m.CharField(max_length=10, default="unpaid")
    expires = m.DateTimeField()
