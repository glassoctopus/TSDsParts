import json
import os
import urllib.request


POSTA_URL = os.environ.get("POSTA_URL", "http://localhost:9000")
POSTA_KEY = os.environ.get("POSTA_API_KEY", "")
POSTA_FROM = os.environ.get("POSTA_FROM", "HoardNotes@TSDsParts.com")
POSTA_TO = os.environ.get("POSTA_TO", "")


def send_email(subject: str, body: str, to: str | None = None) -> None:
    payload = json.dumps({
        "from": POSTA_FROM,
        "to": to or POSTA_TO,
        "subject": subject,
        "text": body,
    }).encode()
    req = urllib.request.Request(
        f"{POSTA_URL}/api/send",
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {POSTA_KEY}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        if resp.status >= 300:
            raise RuntimeError(f"Posta error {resp.status}: {resp.read()!r}")