from django.db import models

class Part(models.Model):
    part_name = models.CharField(max_length=69)
    manufacturer_part_name = models.CharField(max_length=666, blank=True)
    manufacturer_part_number = models.CharField(max_length=666, blank=True)
    internal_part_name = models.CharField(max_length=666, blank=True)
    qr_code = models.CharField(max_length=113)
    description_of_item.TextField(blank=True)
    description_of_usage.TextField(blank=True)
    location.TextField(blank=True)

