import logging
import time

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = (
        "Long-running worker loop: fetch_prices -> compute_volatility -> fetch_news -> "
        "run_sentiment_scoring(finbert) -> [run_sentiment_scoring(cohere) + run_benchmark if "
        "COHERE_API_KEY is set] -> sleep -> repeat. Runs one pass immediately on boot."
    )

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Run a single pass and exit")

    def handle(self, *args, **options):
        while True:
            self._run_pass()
            if options["once"]:
                return
            self.stdout.write(f"run_pipeline_loop: sleeping {settings.SCORING_INTERVAL_SECONDS}s")
            time.sleep(settings.SCORING_INTERVAL_SECONDS)

    def _run_pass(self):
        steps = [
            ("fetch_prices", {}),
            ("compute_volatility", {}),
            ("fetch_news", {}),
            ("run_sentiment_scoring", {"model": "finbert"}),
        ]
        if settings.COHERE_API_KEY:
            steps.append(("run_sentiment_scoring", {"model": "cohere"}))
            steps.append(("run_benchmark", {}))

        for name, kwargs in steps:
            self.stdout.write(f"run_pipeline_loop: running {name} {kwargs}")
            try:
                call_command(name, **kwargs)
            except Exception:
                logger.exception("Pipeline step %s failed, continuing with next step", name)
