from django.core.management.base import BaseCommand, CommandError

from news.models import NewsArticle
from sentiment.services import score_articles


class Command(BaseCommand):
    help = "Score any unscored NewsArticle rows with the given model and update cached summaries."

    def add_arguments(self, parser):
        parser.add_argument("--model", choices=["finbert", "cohere"], required=True)
        parser.add_argument("--limit", type=int, default=None)

    def handle(self, *args, **options):
        model_key = options["model"]
        qs = NewsArticle.objects.exclude(sentiment_scores__model_used=model_key).order_by(
            "-published_at"
        )
        if options.get("limit"):
            qs = qs[: options["limit"]]

        count = score_articles(model_key, list(qs))
        self.stdout.write(self.style.SUCCESS(f"run_sentiment_scoring[{model_key}]: scored {count} articles"))
