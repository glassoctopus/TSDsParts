from django.urls import path

from .views.auth import login_qr, login_credentials, logout_view
from .views.dashboard import dashboard
from .views.scan import scan
from .views.part import part_detail
from .views.transaction import transaction_list
from django.http import HttpResponse

app_name = "inventory"

def _stub(request, *a, **kw):
    return HttpResponse("stub — view not built yet")

urlpatterns = [
    path("", dashboard, name="dashboard"),
    path("login/", login_credentials, name="login_credentials"),
    path("scan-login/", login_qr, name="login_qr"),
    path("logout/", logout_view, name="logout"),
    path("scan/", scan, name="scan"),
    path("parts/<int:pk>/", part_detail, name="part_detail"),
    path("parts/", _stub, name="part_list"),
    path("parts/<int:pk>/transaction/", _stub, name="transaction_create"),
    path("fixtures/<int:pk>/", _stub, name="fixture_detail"),
    path("transactions/", transaction_list, name="transaction_list"),
]

