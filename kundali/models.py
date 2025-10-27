# horoscope/models.py
from django.db import models
from accounts.models import MyUser as User


class Place(models.Model):
    name = models.CharField(max_length=100, unique=True)
    latitude = models.FloatField()
    longitude = models.FloatField()

    def __str__(self):
        return self.name
    
class Chart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    username = models.CharField(max_length=150, default="Anonymous User")
    name = models.CharField(max_length=100)
    dob = models.DateField()
    tob = models.TimeField()
    gender = models.CharField(max_length=10)
    place = models.ForeignKey(Place, on_delete=models.CASCADE)
    latitude = models.FloatField()
    longitude = models.FloatField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Jatak id ({self.id}) - {self.name} - {self.dob} {self.tob} Created by ({self.username})"
    
    class Meta:
        unique_together = ('user', 'name', 'dob', 'tob')