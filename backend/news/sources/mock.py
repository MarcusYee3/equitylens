import json
from datetime import datetime, timezone
from functools import lru_cache

from django.conf import settings

from news.sources.base import NewsItem, NewsSource


@lru_cache(maxsize=1)
def _load_mock_articles() -> dict[str, list[dict]]:
    path = settings.DATA_DIR / "mock_news.json"
    with open(path) as f:
        raw = json.load(f)
    by_ticker: dict[str, list[dict]] = {}
    for entry in raw:
        by_ticker.setdefault(entry["ticker"], []).append(entry)
    return by_ticker


class MockNewsSource(NewsSource):
    """Bundled sample dataset used whenever FINNHUB_API_KEY is not configured."""

    source_key = "mock"

    def fetch_for_ticker(self, ticker: str, since: datetime | None = None) -> list[NewsItem]:
        entries = _load_mock_articles().get(ticker, [])
        items = []
        for entry in entries:
            published_at = datetime.strptime(entry["published_at"], "%Y-%m-%dT%H:%M:%SZ").replace(
                tzinfo=timezone.utc
            )
            if since and published_at < since:
                continue
            items.append(
                NewsItem(
                    headline=entry["headline"],
                    summary=entry["summary"],
                    url=entry["url"],
                    published_at=published_at,
                    external_id=entry["external_id"],
                )
            )
        return items
