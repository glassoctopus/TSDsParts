from django.contrib.auth.hashers import check_password, make_password
from django.conf import settings
from django.db import models

class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    manager = models.BooleanField(default=False)
    name = models.CharField(max_length=69, default="user didn't enter their name", blank=True)
    bio = models.TextField(default="", blank=True)
    image = models.ImageField(upload_to="users/", blank=True, null=True)
    
    qr_content = models.CharField(max_length=121, editable=False, unique=True, null=True, blank=True)
    passcode = models.CharField(max_length=256, blank=True)
    
    def set_passcode(self, raw):
        self.passcode = make_password(raw)
    
    def check_passcode(self, raw):
        return check_password(raw, self.passcode)
    
    def __str__(self):
        return self.name
