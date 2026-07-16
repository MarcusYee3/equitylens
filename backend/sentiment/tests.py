import unittest
from datetime import datetime, timezone

from django.conf import settings
from django.test import TestCase, tag

from equities.models import Equity
from news.models import NewsArticle
from sentiment import services
from sentiment.models import EquitySentimentSummary, SentimentScore
from sentiment.scorers.base import ScoreResult, Scorer
from sentiment.scorers.cohere_scorer import CohereScorer
from sentiment.scorers.finbert import FinBERTScorer
from sentiment.services import score_articles


class FakePositiveScorer(Scorer):
    model_key = "finbert"

    def score(self, text):
        return ScoreResult(label="positive", positive=0.9, negative=0.05, neutral=0.05, latency_ms=1.0)


class ScoreArticlesTests(TestCase):
    def setUp(self):
        self.equity = Equity.objects.create(ticker="AAA", name="Alpha Co")
        self.article = NewsArticle.objects.create(
            equity=self.equity,
            source="mock",
            headline="Great news for shareholders",
            summary="",
            url="https://example.test/1",
            published_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            external_id="1",
        )

    def test_score_articles_creates_score_and_summary(self):
        original = services.SCORER_CLASSES["finbert"]
        services.SCORER_CLASSES["finbert"] = FakePositiveScorer
        try:
            count = score_articles("finbert", [self.article])
        finally:
            services.SCORER_CLASSES["finbert"] = original

        self.assertEqual(count, 1)
        score = SentimentScore.objects.get(news_article=self.article, model_used="finbert")
        self.assertEqual(score.label, "positive")
        self.assertAlmostEqual(score.compound_score, 0.85)

        summary = EquitySentimentSummary.objects.get(equity=self.equity, model_used="finbert")
        self.assertEqual(summary.article_count, 1)
        self.assertAlmostEqual(summary.avg_compound_score, 0.85)

    def test_score_articles_skips_already_scored(self):
        original = services.SCORER_CLASSES["finbert"]
        services.SCORER_CLASSES["finbert"] = FakePositiveScorer
        try:
            score_articles("finbert", [self.article])
            second_pass_count = score_articles("finbert", [self.article])
        finally:
            services.SCORER_CLASSES["finbert"] = original

        self.assertEqual(second_pass_count, 0)
        self.assertEqual(
            SentimentScore.objects.filter(news_article=self.article, model_used="finbert").count(), 1
        )


class AgreementRateTests(TestCase):
    """Mirrors the label-agreement logic used by run_benchmark, without any external calls."""

    def test_agreement_rate_over_label_pairs(self):
        pairs = [("positive", "positive"), ("negative", "neutral"), ("neutral", "neutral")]
        agree_count = sum(1 for finbert_label, cohere_label in pairs if finbert_label == cohere_label)
        self.assertEqual(agree_count / len(pairs), 2 / 3)


@unittest.skipUnless(settings.COHERE_API_KEY, "COHERE_API_KEY not configured")
class CohereScorerLiveTests(TestCase):
    def test_score_returns_a_valid_label(self):
        result = CohereScorer().score("Shares surge after strong earnings")
        self.assertIn(result.label, {"positive", "negative", "neutral"})


class FinBERTScorerTests(TestCase):
    @tag("slow")
    def test_positive_and_negative_headlines(self):
        scorer = FinBERTScorer()
        positive = scorer.score("Company profits soar, shares jump to record high")
        negative = scorer.score("Company shares crash after massive losses reported")
        self.assertEqual(positive.label, "positive")
        self.assertEqual(negative.label, "negative")
