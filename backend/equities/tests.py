from django.db import IntegrityError, transaction
from django.test import TestCase
from rest_framework.test import APITestCase

from equities.models import Equity, PriceBar


class PriceBarConstraintTests(TestCase):
    def test_unique_together_per_day(self):
        equity = Equity.objects.create(ticker="TEST", name="Test Co")
        PriceBar.objects.create(
            equity=equity,
            date="2026-01-01",
            open=1,
            high=2,
            low=0.5,
            close=1.5,
            adj_close=1.5,
            volume=100,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                PriceBar.objects.create(
                    equity=equity,
                    date="2026-01-01",
                    open=1,
                    high=2,
                    low=0.5,
                    close=1.5,
                    adj_close=1.5,
                    volume=100,
                )


class EquityListAPITests(APITestCase):
    def setUp(self):
        Equity.objects.create(ticker="AAA", name="Alpha Co", sector="Tech")
        Equity.objects.create(ticker="BBB", name="Beta Co", sector="Health")

    def test_list_shape(self):
        response = self.client.get("/api/equities/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data["results"]), 2)
        row = data["results"][0]
        for field in ["ticker", "name", "sector", "industry", "latest_volatility", "latest_sentiment"]:
            self.assertIn(field, row)

    def test_search(self):
        response = self.client.get("/api/equities/", {"search": "Alpha"})
        data = response.json()
        self.assertEqual(len(data["results"]), 1)
        self.assertEqual(data["results"][0]["ticker"], "AAA")

    def test_detail(self):
        response = self.client.get("/api/equities/AAA/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["ticker"], "AAA")
