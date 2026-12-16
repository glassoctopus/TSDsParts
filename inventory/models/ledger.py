from django.db import models
from django.utils import timezone
from django.conf import settings
from .transaction import Transaction

class Ledger(models.Model):
    class Period(models.TextChoices):
        DAY = "day", "Day"
        WEEK = "week", "Week"
        MONTH = "month", "Month"
        YEAR = "year", "Year"
        CUSTOM = "custom", "Custom"
    
    
    body = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)
    
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="ledgers_created",)
    
    period = models.CharField(max_length=10, choices=Period.choices)
    period_start = models.DateTimeField()
    period_end = models.DateTimeField()
    
    class Meta:
        ordering = ["-period_start"]
        constraints = [
            models.UniqueConstraint(
                fields=["period","period_start"],
                name="unique_ledger_period_start",
            )
        ]
    
    @property
    def created_by_display(self) -> str:
        return str(self.created_by) if self.created_by else "System"
    
    def __str__(self):
        return f"{self.get_period_display()} {self.period_start:%Y-%m-%d} by {self.created_by_display}"
