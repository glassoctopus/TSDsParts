# inventory/views/operator.py
from django.contrib.auth import login as auth_login
from django.shortcuts import render
from django.views.decorators.http import require_POST

from ..models import UserProfile


@require_POST
def operator_scan(request):
    """Log in the operator whose badge was scanned. No passcode required."""
    code = (request.POST.get("code") or "").strip()
    profile = UserProfile.objects.filter(barcode=code).select_related("user").first()

    if not profile:
        return render(
            request,
            "inventory/partials/scan_result.html",
            {"error": f"No user badge matches \u201c{code}\u201d."},
            status=404,
        )

    auth_login(request, profile.user)
    return render(
        request,
        "inventory/partials/operator_identified.html",
        {"profile": profile},
    )