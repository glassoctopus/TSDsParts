from django.urls import path

from .views.dashboard import dashboard
from .views.scan import scan

app_name = "inventory"

urlpatterns = [
    path("", dashboard, name="dashboard"),
    path("scan/", scan, name="scan"),
]
