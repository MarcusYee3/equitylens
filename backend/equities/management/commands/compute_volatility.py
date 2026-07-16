import logging
import math

import numpy as np
import pandas as pd
from django.core.management.base import BaseCommand

from equities.models import Equity, PriceBar, VolatilityScore

logger = logging.getLogger(__name__)

WINDOW_DAYS = 30
TRADING_DAYS_PER_YEAR = 252


class Command(BaseCommand):
    help = "Compute rolling realized volatility (annualized) from cached PriceBar rows."

    def add_arguments(self, parser):
        parser.add_argument("--tickers", nargs="*", help="Optional subset of tickers to compute")

    def handle(self, *args, **options):
        qs = Equity.objects.filter(is_active=True)
        if options.get("tickers"):
            qs = qs.filter(ticker__in=options["tickers"])

        total_scores = 0
        for equity in qs:
            try:
                total_scores += self._compute_for_equity(equity)
            except Exception:
                logger.exception("Failed to compute volatility for %s, skipping", equity.ticker)

        self.stdout.write(self.style.SUCCESS(f"compute_volatility: upserted {total_scores} scores"))

    @staticmethod
    def _compute_for_equity(equity):
        bars = list(
            PriceBar.objects.filter(equity=equity).order_by("date").values("date", "close")
        )
        if len(bars) < WINDOW_DAYS + 1:
            return 0

        df = pd.DataFrame(bars)
        df["log_return"] = np.log(df["close"] / df["close"].shift(1))
        df["rolling_vol"] = df["log_return"].rolling(WINDOW_DAYS).std() * math.sqrt(
            TRADING_DAYS_PER_YEAR
        )

        recent = df.dropna(subset=["rolling_vol"]).tail(60)
        count = 0
        for _, row in recent.iterrows():
            if pd.isna(row["rolling_vol"]):
                continue
            VolatilityScore.objects.update_or_create(
                equity=equity,
                date=row["date"],
                window_days=WINDOW_DAYS,
                defaults={"realized_vol_annualized": float(row["rolling_vol"])},
            )
            count += 1
        return count
