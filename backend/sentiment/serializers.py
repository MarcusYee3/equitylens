from rest_framework import serializers

from sentiment.models import BenchmarkResultItem, BenchmarkRun, ScoringJob
from sentiment.scorers.cohere_scorer import CohereScorer


class ScoringJobSerializer(serializers.ModelSerializer):
    ticker = serializers.SerializerMethodField()

    class Meta:
        model = ScoringJob
        fields = [
            "id",
            "ticker",
            "status",
            "triggered_at",
            "completed_at",
            "articles_scored",
            "error_message",
        ]

    def get_ticker(self, obj):
        return obj.equity.ticker if obj.equity else None


class BenchmarkResultItemSerializer(serializers.ModelSerializer):
    headline = serializers.CharField(source="news_article.headline", read_only=True)

    class Meta:
        model = BenchmarkResultItem
        fields = [
            "headline",
            "finbert_label",
            "finbert_score",
            "cohere_label",
            "cohere_score",
            "agree",
            "finbert_latency_ms",
            "cohere_latency_ms",
        ]


class BenchmarkRunListSerializer(serializers.ModelSerializer):
    cohere_enabled = serializers.SerializerMethodField()

    class Meta:
        model = BenchmarkRun
        fields = [
            "id",
            "run_at",
            "sample_size",
            "agreement_rate",
            "avg_latency_finbert_ms",
            "avg_latency_cohere_ms",
            "eval_accuracy_finbert",
            "eval_accuracy_cohere",
            "status",
            "cohere_enabled",
        ]

    def get_cohere_enabled(self, obj):
        return CohereScorer().is_available()


class BenchmarkRunDetailSerializer(BenchmarkRunListSerializer):
    items = BenchmarkResultItemSerializer(many=True, read_only=True)

    class Meta(BenchmarkRunListSerializer.Meta):
        fields = BenchmarkRunListSerializer.Meta.fields + ["items"]
