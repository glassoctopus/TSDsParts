from django.db import models
import uuid

class Part(models.Model):
    uid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    part_name = models.CharField(max_length=69)
    manufacturer_part_name = models.CharField(max_length=666, default="", blank=True)
    manufacturer_part_number = models.CharField(max_length=666, default="", blank=True)
    internal_part_name = models.CharField(max_length=666, default="", blank=True)
    image = models.ImageField(upload_to="parts/", blank=True, null=True)
    qr_content = models.CharField(max_length=121, editable=False, unique=True, blank=True, null=True)
    description_of_item = models.TextField(default="", blank=True)
    description_of_usage = models.TextField(default="", blank=True)
    distributors = models.ManyToManyField(
        "inventory.Distributor",
        related_name="supplies_these_parts",
        blank=True,
    )
    location = models.TextField(default="", blank=True)
    last_purchased_from = models.URLField(max_length=666, default="", blank=True)
    amount_in_stock = models.IntegerField(default=0)
    suggested_stock_amount = models.IntegerField(blank=True, null=True)
    suggested_minimum_stock_amount = models.IntegerField(blank=True, null=True)
    suggested_maximum_stock_amount = models.IntegerField(blank=True, null=True)
    used_on_fixtures = models.ManyToManyField(
        "inventory.Fixture",
        through="inventory.PartsOnFixture",
        related_name="parts",
        blank=True,
        )
    
    def __str__(self):
        return self.part_name
    
    @property
    def initial_supplier(self):
        """that supplier"""
        return (
            self.transactions
            .exclude(distributor__isnull=True)
            .order_by("occurred_on", "pk")
            .first()                     
        )
    
    @property
    def current_supplier(self):
        """a supplier, right!?!"""
        return (
            self.transactions
            .exclude(distributor__isnull=True)
            .order_by("-occurred_on", "-pk")
            .first()
        )
        
    @property
    def supplier_history(self):
        """all 'dem"""
        return (
            self.transactions
            .exclude(distributor__isnull=True)
            .order_by("occurred_on")
        )
