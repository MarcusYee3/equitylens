import json
import time
from functools import lru_cache

from django.conf import settings

from sentiment.scorers.base import ScoreResult, Scorer

EMBED_MODEL = "embed-english-v3.0"


@lru_cache(maxsize=1)
def _load_classify_examples():
    import cohere

    path = settings.DATA_DIR / "cohere_classify_examples.json"
    with open(path) as f:
        raw = json.load(f)
    return [cohere.ClassifyExample(text=entry["text"], label=entry["label"]) for entry in raw]


class CohereScorer(Scorer):
    """Scoring layer on Cohere's Embed + Classify endpoints, benchmarked against FinBERT.

    Both endpoints are called for every score(): Embed demonstrates the
    embedding capability named in the resume bullet, while Classify's
    few-shot prediction is the value actually persisted as the sentiment
    label/score.
    """

    model_key = "cohere"

    def __init__(self):
        self._client = None

    def is_available(self) -> bool:
        return bool(settings.COHERE_API_KEY)

    def _get_client(self):
        if self._client is None:
            import cohere

            self._client = cohere.Client(settings.COHERE_API_KEY)
        return self._client

    def score(self, text: str) -> ScoreResult:
        if not self.is_available():
            raise RuntimeError("CohereScorer.score() called without COHERE_API_KEY configured")

        co = self._get_client()
        start = time.perf_counter()

        co.embed(texts=[text], model=EMBED_MODEL, input_type="classification")

        examples = _load_classify_examples()
        response = co.classify(inputs=[text], examples=examples)
        latency_ms = (time.perf_counter() - start) * 1000

        result = response.classifications[0]
        label = result.prediction.lower()
        confidences = {k.lower(): v.confidence for k, v in result.labels.items()}

        return ScoreResult(
            label=label,
            positive=confidences.get("positive", 0.0),
            negative=confidences.get("negative", 0.0),
            neutral=confidences.get("neutral", 0.0),
            latency_ms=latency_ms,
        )
