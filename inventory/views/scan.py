from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from ..models import Part


def _lookup_part(code):
    """Resolve a scanned code to a Part.

    Order: exact qr_code → exact part_name (case-insensitive)
    → exact manufacturer_part_number (case-insensitive).
    Returns None if nothing matches.
    """
    return (
        Part.objects.filter(qr_code=code).first()
        or Part.objects.filter(part_name__iexact=code).first()
        or Part.objects.filter(manufacturer_part_number__iexact=code).first()
    )


@login_required
@require_POST
def scan(request):
    """HTMX POST target for the kiosk scan box.

    Returns an HTML partial into #scan-result.
    Status codes drive the Alpine flash:
      200 = found, 404 = not found, 422 = empty input.
    """
    code = (request.POST.get("code") or "").strip()

    if not code:
        html = render(
            request,
            "inventory/partials/scan_result.html",
            {"error": "Empty scan."},
        ).content
        return HttpResponse(html, status=422)

    part = _lookup_part(code)
    if not part:
        html = render(
            request,
            "inventory/partials/scan_result.html",
            {"error": f"No part for \u201c{code}\u201d."},
        ).content
        return HttpResponse(html, status=404)

    return render(
        request,
        "inventory/partials/scan_result.html",
        {"part": part},
    )