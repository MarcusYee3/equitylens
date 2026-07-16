import logging

from django.core.management.base import BaseCommand

from equities.models import Equity
from news.models import NewsArticle
from news.sources import get_active_source

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Fetch recent news for all active equities via the active NewsSource and upsert NewsArticle rows."

    def add_arguments(self, parser):
        parser.add_argument("--tickers", nargs="*", help="Optional subset of tickers to fetch")

    def handle(self, *args, **options):
        source = get_active_source()
        self.stdout.write(f"Using news source: {source.source_key}")

        qs = Equity.objects.filter(is_active=True)
        if options.get("tickers"):
            qs = qs.filter(ticker__in=options["tickers"])

        total_created = 0
        for equity in qs:
            try:
                items = source.fetch_for_ticker(equity.ticker)
            except Exception:
                logger.exception("Fetching news failed for %s, skipping", equity.ticker)
                continue

            for item in items:
                _, created = NewsArticle.objects.get_or_create(
                    equity=equity,
                    source=source.source_key,
                    external_id=item.external_id,
                    defaults={
                        "headline": item.headline,
                        "summary": item.summary,
                        "url": item.url,
                        "published_at": item.published_at,
                    },
                )
                total_created += created

        self.stdout.write(self.style.SUCCESS(f"fetch_news: {total_created} new articles"))
