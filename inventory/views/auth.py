from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST

from ..models import UserProfile

def _auth_area(request, error=None):
    """ Login/scan in htmx partial """
    return render(
        request,
        "inventory/partials/homescreen_auth_area.html",
        {"auth_error": error},
    )
    
@require_POST
def login_credentials(request):
    """Username + password lign from home"""
    username = (request.POST.get("username") or "").strip()
    password = request.POST.get("password") or ""
    
    user = authenticate(request, username=username, password=password)
    if user is None:
        return _auth_area(request, error="NO USER INPUT, DALLEKS SHALL EXTERMINATE")
    
    auth_login(request, user)
    return _auth_area(request)

@require_POST
def login_qr(request):
    """QR code scan login, looks up UserProfile.qr_code."""
    code = (request.POST.get("code") or "").strip()
    if not code:
        return _auth_area(request, error="Empty scan.")

    profile = UserProfile.objects.filter(qr_code=code).select_related("user").first()
    if profile is None:
        return _auth_area(request, error=f"No user QR code matches \u201c{code}\u201d.")

    auth_login(request, profile.user)
    return _auth_area(request)

@require_POST
def logout_view(request):
    """Sign out. HTMX: return the auth-area partial. Plain POST: redirect to dashboard."""
    auth_logout(request)
    if request.headers.get("HX-Request") == "true":
        return _auth_area(request)
    return redirect("inventory:dashboard")