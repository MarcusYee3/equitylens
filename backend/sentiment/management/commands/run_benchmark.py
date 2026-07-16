import json
import logging

from django.conf import settings
from django.core.management.base import BaseCommand

from news.models import NewsArticle
from sentiment.models import BenchmarkResultItem, BenchmarkRun, SentimentScore
from sentiment.scorers.cohere_scorer import CohereScorer
from sentiment.scorers.finbert import FinBERTScorer
from sentiment.services import article_text, recompute_summary

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = (
        "Benchmark the Cohere Embed+Classify scoring layer against the FinBERT pipeline: "
        "agreement rate + latency over cached news, plus accuracy of both against a held-out "
        "labeled eval set."
    )

    def add_arguments(self, parser):
        parser.add_argument("--sample-size", type=int, default=50)

    def handle(self, *args, **options):
        cohere_scorer = CohereScorer()

        if not cohere_scorer.is_available():
            BenchmarkRun.objects.create(sample_size=0, status="skipped_no_cohere_key")
            self.stdout.write(
                self.style.WARNING("run_benchmark: COHERE_API_KEY not set; recorded a skipped run")
            )
            return

        sample_size = options["sample_size"]
        articles = list(
            NewsArticle.objects.filter(sentiment_scores__model_used="finbert")
            .exclude(sentiment_scores__model_used="cohere")
            .distinct()
            .order_by("-published_at")[:sample_size]
        )

        if not articles:
            self.stdout.write("run_benchmark: no eligible FinBERT-scored, Cohere-unscored articles found")
            return

        run = BenchmarkRun.objects.create(sample_size=len(articles), status="running")

        agree_count = 0
        finbert_latencies, cohere_latencies = [], []
        touched_equity_dates = set()

        for article in articles:
            finbert_score = SentimentScore.objects.get(news_article=article, model_used="finbert")
            try:
                cohere_result = cohere_scorer.score(article_text(article))
            except Exception:
                logger.exception("Cohere scoring failed for article %s during benchmark", article.id)
                continue

            SentimentScore.objects.update_or_create(
                news_article=article,
                model_used="cohere",
                defaults={
                    "label": cohere_result.label,
                    "positive_score": cohere_result.positive,
                    "negative_score": cohere_result.negative,
                    "neutral_score": cohere_result.neutral,
                    "compound_score": cohere_result.compound,
                    "latency_ms": cohere_result.latency_ms,
                },
            )

            agree = finbert_score.label == cohere_result.label
            agree_count += int(agree)
            finbert_latencies.append(finbert_score.latency_ms)
            cohere_latencies.append(cohere_result.latency_ms)
            touched_equity_dates.add((article.equity_id, article.published_at.date()))

            BenchmarkResultItem.objects.create(
                benchmark_run=run,
                news_article=article,
                finbert_label=finbert_score.label,
                finbert_score=finbert_score.compound_score,
                cohere_label=cohere_result.label,
                cohere_score=cohere_result.compound,
                agree=agree,
                finbert_latency_ms=finbert_score.latency_ms,
                cohere_latency_ms=cohere_result.latency_ms,
            )

        n = len(finbert_latencies)
        if n == 0:
            run.status = "failed"
            run.save()
            self.stdout.write(self.style.ERROR("run_benchmark: all Cohere calls failed"))
            return

        run.agreement_rate = agree_count / n
        run.avg_latency_finbert_ms = sum(finbert_latencies) / n
        run.avg_latency_cohere_ms = sum(cohere_latencies) / n
        run.eval_accuracy_finbert, run.eval_accuracy_cohere = self._eval_accuracy(
            FinBERTScorer(), cohere_scorer
        )
        run.status = "complete"
        run.save()

        for equity_id, date in touched_equity_dates:
            recompute_summary(equity_id, date, "cohere")

        self.stdout.write(
            self.style.SUCCESS(
                f"run_benchmark: n={n} agreement_rate={run.agreement_rate:.2f} "
                f"finbert_ms={run.avg_latency_finbert_ms:.1f} cohere_ms={run.avg_latency_cohere_ms:.1f}"
            )
        )

    @staticmethod
    def _eval_accuracy(finbert_scorer, cohere_scorer):
        """Score the bundled held-out eval set with both models and compare to ground truth."""
        path = settings.DATA_DIR / "sentiment_eval_set.json"
        with open(path) as f:
            eval_set = json.load(f)

        finbert_correct, cohere_correct = 0, 0
        for entry in eval_set:
            try:
                if finbert_scorer.score(entry["text"]).label == entry["label"]:
                    finbert_correct += 1
            except Exception:
                logger.exception("FinBERT eval scoring failed")
            try:
                if cohere_scorer.score(entry["text"]).label == entry["label"]:
                    cohere_correct += 1
            except Exception:
                logger.exception("Cohere eval scoring failed")

        n = len(eval_set)
        return finbert_correct / n, cohere_correct / n
