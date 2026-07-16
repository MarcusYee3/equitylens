from django.db import models

from equities.models import Equity
from news.models import NewsArticle

MODEL_CHOICES = [
    ("finbert", "FinBERT (HuggingFace)"),
    ("cohere", "Cohere Embed + Classify"),
]

LABEL_CHOICES = [
    ("positive", "Positive"),
    ("negative", "Negative"),
    ("neutral", "Neutral"),
]


class SentimentScore(models.Model):
    news_article = models.ForeignKey(
        NewsArticle, on_delete=models.CASCADE, related_name="sentiment_scores"
    )
    model_used = models.CharField(max_length=16, choices=MODEL_CHOICES)
    label = models.CharField(max_length=16, choices=LABEL_CHOICES)
    positive_score = models.FloatField()
    negative_score = models.FloatField()
    neutral_score = models.FloatField()
    compound_score = models.FloatField()
    latency_ms = models.FloatField()
    scored_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["news_article", "model_used"], name="unique_score_per_article_model"
            ),
        ]
        indexes = [models.Index(fields=["news_article", "model_used"])]

    def __str__(self):
        return f"{self.news_article_id} [{self.model_used}] {self.label} ({self.compound_score:.2f})"


class EquitySentimentSummary(models.Model):
    equity = models.ForeignKey(
        Equity, on_delete=models.CASCADE, related_name="sentiment_summaries"
    )
    date = models.DateField()
    model_used = models.CharField(max_length=16, choices=MODEL_CHOICES)
    avg_compound_score = models.FloatField()
    positive_count = models.PositiveIntegerField(default=0)
    negative_count = models.PositiveIntegerField(default=0)
    neutral_count = models.PositiveIntegerField(default=0)
    article_count = models.PositiveIntegerField(default=0)
    computed_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["equity", "date", "model_used"], name="unique_summary_per_day_model"
            ),
        ]
        ordering = ["-date"]
        indexes = [models.Index(fields=["equity", "model_used", "-date"])]

    def __str__(self):
        return f"{self.equity.ticker} {self.date} [{self.model_used}] avg={self.avg_compound_score:.2f}"


class BenchmarkRun(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("running", "Running"),
        ("complete", "Complete"),
        ("skipped_no_cohere_key", "Skipped (no Cohere key)"),
        ("failed", "Failed"),
    ]

    run_at = models.DateTimeField(auto_now_add=True)
    sample_size = models.PositiveIntegerField(default=0)
    agreement_rate = models.FloatField(null=True, blank=True)
    avg_latency_finbert_ms = models.FloatField(null=True, blank=True)
    avg_latency_cohere_ms = models.FloatField(null=True, blank=True)
    eval_accuracy_finbert = models.FloatField(null=True, blank=True)
    eval_accuracy_cohere = models.FloatField(null=True, blank=True)
    status = models.CharField(max_length=32, choices=STATUS_CHOICES, default="pending")

    class Meta:
        ordering = ["-run_at"]

    def __str__(self):
        return f"BenchmarkRun#{self.id} {self.status} n={self.sample_size}"


class BenchmarkResultItem(models.Model):
    benchmark_run = models.ForeignKey(
        BenchmarkRun, on_delete=models.CASCADE, related_name="items"
    )
    news_article = models.ForeignKey(NewsArticle, on_delete=models.CASCADE)
    finbert_label = models.CharField(max_length=16)
    finbert_score = models.FloatField()
    cohere_label = models.CharField(max_length=16)
    cohere_score = models.FloatField()
    agree = models.BooleanField()
    finbert_latency_ms = models.FloatField()
    cohere_latency_ms = models.FloatField()

    def __str__(self):
        return f"BenchmarkResultItem run={self.benchmark_run_id} agree={self.agree}"


class ScoringJob(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("running", "Running"),
        ("complete", "Complete"),
        ("failed", "Failed"),
    ]

    equity = models.ForeignKey(
        Equity, on_delete=models.CASCADE, related_name="scoring_jobs", null=True, blank=True
    )
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="pending")
    triggered_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    articles_scored = models.PositiveIntegerField(default=0)
    error_message = models.TextField(blank=True)

    class Meta:
        ordering = ["-triggered_at"]

    def __str__(self):
        target = self.equity.ticker if self.equity else "ALL"
        return f"ScoringJob#{self.id} [{target}] {self.status}"
