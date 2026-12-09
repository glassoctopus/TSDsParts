#creates user readable recap of transactions. 
#Orginizes transactions into user friendly text and informs of quantity and suggested reordering needs.
#informs the alret e-mail. View heavy for the output.
import Transaction from .transaction

from django.db import models

class Ledger(models.Model):
    day = models.TextField(blank=True)
    week = models.TextField(blank=True)
    month = models.TextField(blank=True)
    year = models.TextField(blank=True)
    