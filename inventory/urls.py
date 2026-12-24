from django.urls import path

from .views.auth import login_qr, login_credentials, logout_view
from .views.dashboard import dashboard
from .views.brand import brand_detail, brand_list
from .views.fixture import fixture_detail, fixture_list
from .views.part import part_autocomplete, part_create, part_detail, part_list, part_options, fixture_options, part_update
from .views.order import order_create, order_detail, order_list, part_pick_for_order
from .views.scan import scan
from .views.transaction import transaction_create, transaction_list, transaction_confirm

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
    path("parts/autocomplete/", part_autocomplete, name="part_autocomplete"),
    path("parts/new/", part_create, name="part_create"),
    path("parts/options/", part_options, name="part_options"),
    path("parts/<int:pk>/", part_detail, name="part_detail"),
    path("parts/<int:pk>/edit/", part_update, name="part_update"),
    path("parts/<int:part_pk>/transaction/", transaction_create, name="transaction_create"),
    path("parts/<int:part_pk>/transaction/confirm/", transaction_confirm, name="transaction_confirm"),
    
    path("orders/", order_list, name="order_list"),
    path("orders/new/", order_create, name="order_create"),
    path("orders/<int:pk>/", order_detail, name="order_detail"),
    path("orders/<int:order_pk>/pick-part/", part_pick_for_order, name="part_pick_for_order"),
    # path("orders/<int:pk>/close/", order_close, name="order_close"),
    
    path("transactions/", transaction_list, name="transaction_list"),
    
]

