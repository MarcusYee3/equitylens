import logging
from datetime import datetime, timedelta, timezone

import requests

from news.sources.base import NewsItem, NewsSource

logger = logging.getLogger(__name__)

BASE_URL = "https://finnhub.io/api/v1/company-news"
DEFAULT_LOOKBACK_DAYS = 7
REQUEST_TIMEOUT_SECONDS = 10


class FinnhubNewsSource(NewsSource):
    source_key = "finnhub"

    def __init__(self, api_key: str):
        self.api_key = api_key

    def fetch_for_ticker(self, ticker: str, since: datetime | None = None) -> list[NewsItem]:
        since = since or (datetime.now(timezone.utc) - timedelta(days=DEFAULT_LOOKBACK_DAYS))
        params = {
            "symbol": ticker,
            "from": since.date().isoformat(),
            "to": datetime.now(timezone.utc).date().isoformat(),
            "token": self.api_key,
        }
        try:
            resp = requests.get(BASE_URL, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
            resp.raise_for_status()
            payload = resp.json()
        except Exception:
            logger.exception("Finnhub fetch failed for %s", ticker)
            return []

        items = []
        for entry in payload:
            try:
                items.append(
                    NewsItem(
                        headline=entry["headline"],
                        summary=entry.get("summary", ""),
                        url=entry.get("url", ""),
                        published_at=datetime.fromtimestamp(entry["datetime"], tz=timezone.utc),
                        external_id=str(entry["id"]),
                    )
                )
            except (KeyError, TypeError):
                continue
        return items
