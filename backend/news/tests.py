from django.test import TestCase, override_settings

from news.sources import get_active_source
from news.sources.finnhub import FinnhubNewsSource
from news.sources.mock import MockNewsSource


class MockNewsSourceTests(TestCase):
    def test_known_ticker_returns_items(self):
        items = MockNewsSource().fetch_for_ticker("AAPL")
        self.assertGreater(len(items), 0)
        self.assertTrue(all(item.headline for item in items))

    def test_unknown_ticker_returns_empty(self):
        items = MockNewsSource().fetch_for_ticker("ZZZZ_NOT_A_TICKER")
        self.assertEqual(items, [])


class ActiveSourceSelectionTests(TestCase):
    @override_settings(FINNHUB_API_KEY="")
    def test_defaults_to_mock_without_key(self):
        self.assertIsInstance(get_active_source(), MockNewsSource)

    @override_settings(FINNHUB_API_KEY="dummy-key")
    def test_uses_finnhub_with_key(self):
        self.assertIsInstance(get_active_source(), FinnhubNewsSource)
