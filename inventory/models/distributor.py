from django.db import models

class Distributor(models.Model):
    name = models.CharField(max_length=169, unique=True)
    website = models.URLField(max_length=666, blank=True, default="")
    notes = models.TextField(blank=True, default="")
    
    class Meta:
        ordering = ["name"]
        
    def __str__(self):
        return self.name