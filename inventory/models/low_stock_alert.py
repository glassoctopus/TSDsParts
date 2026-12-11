from django.db import models
from django.utils import timezone

class LowStockAlert(models.Model):
    sent_at = models.DateTimeField(default=timezone.now)
    part_count = models.IntegerField(blank=True, default="0")
    body = models.TextField()
    
    class Meta:
        ordering = ["-sent_at"]
        
    def __str__(self):
        return f"{self.sent_at:%Y-%m-%d %H:%M} - {self.part_count} parts"
