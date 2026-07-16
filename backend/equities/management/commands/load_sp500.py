import csv

from django.conf import settings
from django.core.management.base import BaseCommand

from equities.models import Equity


class Command(BaseCommand):
    help = "Idempotently load the bundled S&P 500 constituent list into the Equity table."

    def handle(self, *args, **options):
        csv_path = settings.DATA_DIR / "sp500.csv"
        created, updated = 0, 0
        with open(csv_path, newline="") as f:
            for row in csv.DictReader(f):
                _, was_created = Equity.objects.update_or_create(
                    ticker=row["ticker"],
                    defaults={
                        "name": row["name"],
                        "sector": row["sector"],
                        "industry": row["industry"],
                    },
                )
                created += was_created
                updated += not was_created
        self.stdout.write(
            self.style.SUCCESS(f"load_sp500: {created} created, {updated} already present/updated")
        )
