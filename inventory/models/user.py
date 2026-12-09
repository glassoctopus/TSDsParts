from django.db import models

class User(models.Model):
    manager = models.BooleanField(default=False)
    name = models.CharField(blank=False)
    bio = models.TextField(blank=True, null=True)
    image = models.ImageField(upload_to="users", blank=True, null=True)
    