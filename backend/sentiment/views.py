from django.core.management import call_command
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from equities.models import Equity
from news.models import NewsArticle
from sentiment.models import BenchmarkRun, ScoringJob
from sentiment.scorers.cohere_scorer import CohereScorer
from sentiment.serializers import (
    BenchmarkRunDetailSerializer,
    BenchmarkRunListSerializer,
    ScoringJobSerializer,
)
from sentiment.services import score_articles

DEMO_TRIGGER_ARTICLE_LIMIT = 20
DEFAULT_BENCHMARK_SAMPLE_SIZE = 20


class ScoringJobViewSet(
    mixins.CreateModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    """Demo trigger: synchronously FinBERT-scores a small batch of unscored
    articles (optionally scoped to one ticker) and returns the job result."""

    queryset = ScoringJob.objects.all()
    serializer_class = ScoringJobSerializer
    throttle_classes = [AnonRateThrottle]

    def create(self, request, *args, **kwargs):
        ticker = request.data.get("ticker")
        equity = get_object_or_404(Equity, ticker=ticker.upper()) if ticker else None

        job = ScoringJob.objects.create(equity=equity, status="running")
        try:
            qs = NewsArticle.objects.all()
            if equity:
                qs = qs.filter(equity=equity)
            qs = qs.exclude(sentiment_scores__model_used="finbert").order_by("-published_at")[
                :DEMO_TRIGGER_ARTICLE_LIMIT
            ]
            job.articles_scored = score_articles("finbert", list(qs))
            job.status = "complete"
            job.completed_at = timezone.now()
        except Exception as exc:  # pragma: no cover - defensive
            job.status = "failed"
            job.error_message = str(exc)
        job.save()

        return Response(self.get_serializer(job).data, status=status.HTTP_201_CREATED)


class BenchmarkRunViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    queryset = BenchmarkRun.objects.all()
    throttle_classes = [AnonRateThrottle]

    def get_serializer_class(self):
        if self.action == "retrieve":
            return BenchmarkRunDetailSerializer
        return BenchmarkRunListSerializer

    def create(self, request, *args, **kwargs):
        if not CohereScorer().is_available():
            return Response(
                {
                    "detail": "Cohere comparison disabled: set COHERE_API_KEY to enable benchmarking.",
                    "cohere_enabled": False,
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        sample_size = int(request.data.get("sample_size", DEFAULT_BENCHMARK_SAMPLE_SIZE))
        call_command("run_benchmark", sample_size=sample_size)
        latest = BenchmarkRun.objects.first()
        return Response(
            BenchmarkRunDetailSerializer(latest).data, status=status.HTTP_201_CREATED
        )
