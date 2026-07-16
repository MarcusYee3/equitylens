from django.db import models


class Equity(models.Model):
    ticker = models.CharField(max_length=16, unique=True, db_index=True)
    name = models.CharField(max_length=255)
    sector = models.CharField(max_length=128, blank=True)
    industry = models.CharField(max_length=128, blank=True)
    is_active = models.BooleanField(default=True)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["ticker"]
        verbose_name_plural = "equities"

    def __str__(self):
        return f"{self.ticker} ({self.name})"


class PriceBar(models.Model):
    equity = models.ForeignKey(Equity, on_delete=models.CASCADE, related_name="price_bars")
    date = models.DateField()
    open = models.FloatField()
    high = models.FloatField()
    low = models.FloatField()
    close = models.FloatField()
    adj_close = models.FloatField()
    volume = models.BigIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["equity", "date"], name="unique_pricebar_per_day"),
        ]
        ordering = ["-date"]
        indexes = [models.Index(fields=["equity", "-date"])]

    def __str__(self):
        return f"{self.equity.ticker} {self.date} close={self.close}"


class VolatilityScore(models.Model):
    equity = models.ForeignKey(Equity, on_delete=models.CASCADE, related_name="volatility_scores")
    date = models.DateField()
    window_days = models.PositiveSmallIntegerField(default=30)
    realized_vol_annualized = models.FloatField()
    computed_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["equity", "date", "window_days"], name="unique_volscore_per_day_window"
            ),
        ]
        ordering = ["-date"]
        indexes = [models.Index(fields=["equity", "-date"])]

    def __str__(self):
        return f"{self.equity.ticker} {self.date} vol={self.realized_vol_annualized:.4f}"
