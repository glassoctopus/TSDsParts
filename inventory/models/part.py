from django.db import models

class Part(models.Model):
    part_name = models.CharField(max_length=69)
    manufacturer_part_name = models.CharField(max_length=666, blank=True)
    manufacturer_part_number = models.CharField(max_length=666, blank=True)
    internal_part_name = models.CharField(max_length=666, blank=True)
    image = models.ImageField(upload_to="parts/", blank=True, null=True)
    qr_code = models.CharField(max_length=113)
    description_of_item = models.TextField(null=True)
    description_of_usage = models.TextField(null=True)
    location = models.TextField(null=True)
    last_purchased_from = models.URLField(null=True)
    amount_in_stock = models.IntegerField(blank=True)
    suggested_stock_amount = models.IntegerField(blank=True, null=True)
    suggested_minimum_stock_amount = models.IntegerField(blank=True, null=True)
    suggested_maximum_stock_amount = models.IntegerField(blank=True, null=True)
    used_on_fixture(s) =
    
    


