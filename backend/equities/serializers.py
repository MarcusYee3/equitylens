from rest_framework import serializers

from equities.models import Equity
from sentiment.models import EquitySentimentSummary


class EquityListSerializer(serializers.ModelSerializer):
    latest_volatility = serializers.SerializerMethodField()
    latest_sentiment = serializers.SerializerMethodField()

    class Meta:
        model = Equity
        fields = [
            "ticker",
            "name",
            "sector",
            "industry",
            "latest_volatility",
            "latest_sentiment",
        ]

    def get_latest_volatility(self, obj):
        bar = obj.volatility_scores.order_by("-date").first()
        if not bar:
            return None
        return {"date": bar.date, "realized_vol_annualized": bar.realized_vol_annualized}

    def get_latest_sentiment(self, obj):
        summary = (
            EquitySentimentSummary.objects.filter(equity=obj, model_used="finbert")
            .order_by("-date")
            .first()
        )
        if not summary:
            return None
        return {
            "date": summary.date,
            "avg_compound_score": summary.avg_compound_score,
            "article_count": summary.article_count,
        }


class EquityDetailSerializer(serializers.ModelSerializer):
    time_series = serializers.SerializerMethodField()

    class Meta:
        model = Equity
        fields = ["ticker", "name", "sector", "industry", "time_series"]

    def get_time_series(self, obj):
        prices = {p.date: p for p in obj.price_bars.order_by("-date")[:180]}
        vols = {v.date: v for v in obj.volatility_scores.filter(window_days=30).order_by("-date")[:180]}
        sentiments = {
            s.date: s
            for s in EquitySentimentSummary.objects.filter(
                equity=obj, model_used="finbert"
            ).order_by("-date")[:180]
        }
        dates = sorted(set(prices) | set(vols) | set(sentiments))
        series = []
        for d in dates:
            series.append(
                {
                    "date": d,
                    "close": prices[d].close if d in prices else None,
                    "volatility": vols[d].realized_vol_annualized if d in vols else None,
                    "sentiment_avg": sentiments[d].avg_compound_score if d in sentiments else None,
                }
            )
        return series
