from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from inventory.models import Ledger, Transaction
from inventory.services.ledger import persist_ledger


class Command(BaseCommand):
    help = "Generate a ledger report."

    def add_arguments(self, parser):
        parser.add_argument(
            "--period",
            choices=["day", "week", "month", "year", "custom"],
            required=True,
        )
        parser.add_argument("--start", help="ISO datetime (custom only)")
        parser.add_argument("--end", help="ISO datetime (custom only)")
        parser.add_argument("--user", help="Username of generator (omit for System)")
        parser.add_argument("--force", action="store_true", help="Skip empty-window check")

    def _parse_aware(self, s: str) -> datetime:
        dt = datetime.fromisoformat(s)
        return dt if timezone.is_aware(dt) else timezone.make_aware(dt)

    def _window_from_last(self, period: str, now: datetime) -> tuple[datetime, datetime]:
        """Option A: start = last ledger's period_end, else a sensible default."""
        last = (
            Ledger.objects
            .filter(period=period)
            .order_by("-period_end")
            .first()
        )
        if last:
            return last.period_end, now
        if period == "day":
            return now - timedelta(days=1), now
        if period == "week":
            return now - timedelta(days=7), now
        if period == "month":
            first_this = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            return (first_this - timedelta(days=1)).replace(day=1), now
        # year
        return now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0).replace(year=now.year - 1), now

    def handle(self, *args, **opts):
        now = timezone.localtime()
        period = opts["period"]

        if period == "custom":
            if not (opts["start"] and opts["end"]):
                raise CommandError("--period custom requires --start and --end (ISO datetime).")
            start = self._parse_aware(opts["start"])
            end = self._parse_aware(opts["end"])
            if start >= end:
                raise CommandError("--start must be before --end.")
        else:
            start, end = self._window_from_last(period, now)

        # Skip-if-empty only for scheduled runs (custom always produces a row)
        if period != "custom" and not opts["force"]:
            if not Transaction.objects.filter(
                occurred_on__gte=start, occurred_on__lt=end
            ).exists():
                self.stdout.write("No transactions in window; skipping.")
                return

        created_by = None
        if opts["user"]:
            try:
                created_by = get_user_model().objects.get(username=opts["user"])
            except get_user_model().DoesNotExist:
                raise CommandError(f"No user with username {opts['user']!r}.")

        ledger = persist_ledger(period, start, end, created_by=created_by)
        self.stdout.write(
            f"Created {ledger} ({len(ledger.body)} chars, "
            f"window {start:%Y-%m-%d %H:%M} → {end:%Y-%m-%d %H:%M})"
        )