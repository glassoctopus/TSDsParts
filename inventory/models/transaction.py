from django.db import models
from django.conf import settings
from django.utils import timezone

class Transaction(models.Model):
    part = models.ForeignKey("inventory.Part", on_delete=models.PROTECT, related_name="transactions")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="transactions")

    amount_received = models.IntegerField(null=True, blank=True)
    amount_taken = models.IntegerField(null=True, blank=True)
    deposit = models.BooleanField(default=False)
    inventory_check = models.BooleanField(default=False)
    inventory_amount_overwrite = models.IntegerField(null=True, blank=True)
    
    supplier_name = models.CharField(max_length=169, default="", blank=True)
    supplier_url = models.URLField(max_length=666, default="", blank=True)
    supplier_as_of_date = models.DateField(null=true, blank=true)
    
    stock_before = models.IntegerField()
    stock_after = models.IntegerField()
    
    occurred_on = models.DateTimeField(default=timezone.now)
    
    class Meta:
        ordering = [-occurance]
    
    def __str__(self):
        amount = self.amount_received if self.deposit else self.amount_taken
        return f"{self.pk}: {self.part} in the amount of:{amount or 0} by {self.user}"
