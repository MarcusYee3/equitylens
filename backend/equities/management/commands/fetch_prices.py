import logging

import pandas as pd
import yfinance as yf
from django.core.management.base import BaseCommand
from django.db import transaction

from equities.models import Equity, PriceBar

logger = logging.getLogger(__name__)

CHUNK_SIZE = 75
PERIOD = "6mo"


class Command(BaseCommand):
    help = "Batch-download historical OHLCV bars via yfinance and upsert PriceBar rows."

    def add_arguments(self, parser):
        parser.add_argument("--tickers", nargs="*", help="Optional subset of tickers to fetch")

    def handle(self, *args, **options):
        qs = Equity.objects.filter(is_active=True)
        if options.get("tickers"):
            qs = qs.filter(ticker__in=options["tickers"])
        equities = {e.ticker: e for e in qs}
        tickers = list(equities.keys())

        total_bars = 0
        for i in range(0, len(tickers), CHUNK_SIZE):
            chunk = tickers[i : i + CHUNK_SIZE]
            self.stdout.write(f"Fetching prices for {len(chunk)} tickers ({i}-{i + len(chunk)})...")
            try:
                data = yf.download(
                    chunk,
                    period=PERIOD,
                    group_by="ticker",
                    auto_adjust=False,
                    threads=True,
                    progress=False,
                )
            except Exception:
                logger.exception("Batch download failed for chunk starting at %s", chunk[0])
                continue

            for ticker in chunk:
                try:
                    df = self._extract_ticker_frame(data, ticker, single=len(chunk) == 1)
                    if df is None or df.empty:
                        continue
                    total_bars += self._upsert_bars(equities[ticker], df)
                except Exception:
                    logger.exception("Failed to process price data for %s, skipping", ticker)

        self.stdout.write(self.style.SUCCESS(f"fetch_prices: upserted {total_bars} price bars"))

    @staticmethod
    def _extract_ticker_frame(data, ticker, single):
        if single:
            return data
        if ticker not in data.columns.get_level_values(0):
            return None
        return data[ticker]

    @staticmethod
    @transaction.atomic
    def _upsert_bars(equity, df):
        count = 0
        for idx, row in df.iterrows():
            if pd.isna(row.get("Close")):
                continue
            date = idx.date() if hasattr(idx, "date") else idx
            PriceBar.objects.update_or_create(
                equity=equity,
                date=date,
                defaults={
                    "open": float(row["Open"]),
                    "high": float(row["High"]),
                    "low": float(row["Low"]),
                    "close": float(row["Close"]),
                    "adj_close": float(row.get("Adj Close", row["Close"])),
                    "volume": int(row["Volume"]) if not pd.isna(row["Volume"]) else 0,
                },
            )
            count += 1
        return count
