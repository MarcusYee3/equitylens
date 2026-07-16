from django.db import models

from equities.models import Equity


class NewsArticle(models.Model):
    SOURCE_CHOICES = [
        ("finnhub", "Finnhub"),
        ("mock", "Mock (bundled sample dataset)"),
    ]

    equity = models.ForeignKey(Equity, on_delete=models.CASCADE, related_name="news_articles")
    source = models.CharField(max_length=16, choices=SOURCE_CHOICES)
    headline = models.CharField(max_length=512)
    summary = models.TextField(blank=True)
    url = models.URLField(max_length=1024, blank=True)
    published_at = models.DateTimeField()
    external_id = models.CharField(max_length=128)
    fetched_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["equity", "source", "external_id"], name="unique_article_per_source"
            ),
        ]
        ordering = ["-published_at"]
        indexes = [models.Index(fields=["equity", "-published_at"])]

    def __str__(self):
        return f"[{self.equity.ticker}] {self.headline[:60]}"
