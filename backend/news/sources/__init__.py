from django.conf import settings

from news.sources.base import NewsSource
from news.sources.finnhub import FinnhubNewsSource
from news.sources.mock import MockNewsSource


def get_active_source() -> NewsSource:
    """Return the Finnhub source if a key is configured, else the bundled mock source.

    This is the single seam that makes the whole app demoable with zero
    configuration: every caller goes through this function rather than
    picking a source directly.
    """
    if settings.FINNHUB_API_KEY:
        return FinnhubNewsSource(api_key=settings.FINNHUB_API_KEY)
    return MockNewsSource()


__all__ = ["get_active_source", "NewsSource"]
