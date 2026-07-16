import logging

from django.db.models import Avg, Count

from sentiment.models import EquitySentimentSummary, SentimentScore
from sentiment.scorers.base import Scorer
from sentiment.scorers.cohere_scorer import CohereScorer
from sentiment.scorers.finbert import FinBERTScorer

logger = logging.getLogger(__name__)

SCORER_CLASSES = {
    "finbert": FinBERTScorer,
    "cohere": CohereScorer,
}


def get_scorer(model_key: str) -> Scorer:
    return SCORER_CLASSES[model_key]()


def article_text(article) -> str:
    return f"{article.headline}. {article.summary}".strip()


def score_articles(model_key: str, articles) -> int:
    """Score any of the given articles not yet scored by model_key, then
    recompute the EquitySentimentSummary rollups they affect."""
    scorer = get_scorer(model_key)
    if not scorer.is_available():
        logger.info("Scorer %s unavailable (missing API key), skipping", model_key)
        return 0

    already_scored_ids = set(
        SentimentScore.objects.filter(model_used=model_key, news_article__in=articles).values_list(
            "news_article_id", flat=True
        )
    )

    scored = 0
    touched_equity_dates = set()
    for article in articles:
        if article.id in already_scored_ids:
            continue
        try:
            result = scorer.score(article_text(article))
        except Exception:
            logger.exception("Scoring failed for article %s with %s", article.id, model_key)
            continue
        SentimentScore.objects.create(
            news_article=article,
            model_used=model_key,
            label=result.label,
            positive_score=result.positive,
            negative_score=result.negative,
            neutral_score=result.neutral,
            compound_score=result.compound,
            latency_ms=result.latency_ms,
        )
        scored += 1
        touched_equity_dates.add((article.equity_id, article.published_at.date()))

    for equity_id, date in touched_equity_dates:
        recompute_summary(equity_id, date, model_key)

    return scored


def recompute_summary(equity_id: int, date, model_key: str) -> None:
    scores = SentimentScore.objects.filter(
        news_article__equity_id=equity_id,
        news_article__published_at__date=date,
        model_used=model_key,
    )
    agg = scores.aggregate(avg=Avg("compound_score"), count=Count("id"))
    if not agg["count"]:
        return
    EquitySentimentSummary.objects.update_or_create(
        equity_id=equity_id,
        date=date,
        model_used=model_key,
        defaults={
            "avg_compound_score": agg["avg"],
            "positive_count": scores.filter(label="positive").count(),
            "negative_count": scores.filter(label="negative").count(),
            "neutral_count": scores.filter(label="neutral").count(),
            "article_count": agg["count"],
        },
    )
