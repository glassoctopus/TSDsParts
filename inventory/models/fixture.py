from django.db import models

class Fixture(models.Model):
    brand = models.ForeignKey(Brand, on_delete=models.PROTECT, related_name="fixtures")
    model_name = models.Charfield(max_length=169)
    image = models.ImageField(upload_to="fixtures/", blank=True, null=True)
    ip_rated = models.BooleanField(default=False)
    amount_in_inventory = models.IntegerField(blank=True, null=True)
    total_of_part_types_for_fixture_in_inventory = models.IntegerField(blank=True, null=True) #sum rows of parts related to each fixture, noting the fixture(s) that shares it
    total_of_parts_for_fixture_in_inventory = models.IntegerField(blank=True, null=True) #sum of amount of the total parts related to this fixture, noting the fixture(s) that shares it
    parts_shared_with_other_fixtures = models.ForeignKey("part_shared_among_fixtures", on_delete=models.PROTECT, related_name="shared_parts")
    
    
    