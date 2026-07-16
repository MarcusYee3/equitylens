from rest_framework import serializers

from news.models import NewsArticle


class NewsArticleSerializer(serializers.ModelSerializer):
    scores = serializers.SerializerMethodField()

    class Meta:
        model = NewsArticle
        fields = ["id", "headline", "summary", "url", "published_at", "source", "scores"]

    def get_scores(self, obj):
        return [
            {
                "model_used": s.model_used,
                "label": s.label,
                "compound_score": s.compound_score,
            }
            for s in obj.sentiment_scores.all()
        ]
