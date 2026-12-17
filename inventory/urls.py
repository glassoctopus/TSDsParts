from django.urls import path

from .views.auth import login_qr, login_credentials, logout_view
from .views.dashboard import dashboard
from .views.brand import brand_detail, brand_list
from .views.fixture import fixture_detail, fixture_list
from .views.part import fixture_options, part_detail, part_list
from .views.scan import scan
from .views.transaction import transaction_create, transaction_list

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
    
    path("brands/", brand_list, name="brand_list"),
    path("brands/<int:pk>/", brand_detail, name="brand_detail"),
    
    path("fixtures/", fixture_list, name="fixture_list"),
    path("fixtures/options/", fixture_options, name="fixture_options"),
    path("fixtures/<int:pk>/", fixture_detail, name="fixture_detail"),
    
    path("parts/", part_list, name="part_list"),
    path("parts/<int:pk>/", part_detail, name="part_detail"),
    path("parts/<int:pk>/transaction/", transaction_create, name="transaction_create"),
    
    path("transactions/", transaction_list, name="transaction_list"),
    
]

