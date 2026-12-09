from django.db import models

class Brand(models.Model):
    name = models.CharField(max_length=113, unique=True)
    amount_in_inventory = models.IntegerField(blank=True, null=True)
    
    