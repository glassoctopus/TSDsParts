from django.db import models

class Transaction(models.Model):
    part = models.ForeignKey("inventory.Part")
    user = models.ForeignKey("user.User")
    initial_supplier_name = models.CharField(null=True, blank=True)
    initial_supplier = models.BooleanField(default=False)
    initial_supplier_url = models.URLField(null=True, blank=True)
    initial_input_date = models.DateField()
    most_recent_supplier_name = models.CharField(null=True, blank=True)
    most_recent_supplier = models.BooleanField(default=False)
    most_recent_supplier_url = models.URLField(null=True, blank=True)
    most_recent_supplier_date = models.DateField()
    new_supplier_name = models.CharField(null=True, blank=True)
    new_supplier = models.BooleanField(default=False)
    new_supplier_url = models.URLField(null=True, blank=True)
    new_supplier_date = models.DateField()
    deposit = models.BooleanField(default=False)
    amount_received = models.IntegerField(null=True, blank=True)
    amount_taken = models.IntegerField(null=True, blank=True)
    inventory_check = models.BooleanField(default=False)
    inventory_amount_overwrite = models.IntegerField(null=True, blank=True)
       