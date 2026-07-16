from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


@dataclass
class NewsItem:
    headline: str
    summary: str
    url: str
    published_at: datetime
    external_id: str


class NewsSource(ABC):
    """Common interface both the live Finnhub source and the mock fallback implement."""

    source_key: str

    @abstractmethod
    def fetch_for_ticker(self, ticker: str, since: datetime | None = None) -> list[NewsItem]:
        """Return recent news items for a given ticker."""
        raise NotImplementedError
