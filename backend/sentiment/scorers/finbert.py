import time

from sentiment.scorers.base import ScoreResult, Scorer

_PIPELINE = None


def _get_pipeline():
    """Lazily load the FinBERT pipeline once per process.

    ProsusAI/finbert is ~440MB; loading it per-call would be disastrous for
    throughput, so this module-level singleton is the whole point.
    """
    global _PIPELINE
    if _PIPELINE is None:
        from transformers import pipeline

        _PIPELINE = pipeline(
            "text-classification",
            model="ProsusAI/finbert",
            top_k=None,
        )
    return _PIPELINE


class FinBERTScorer(Scorer):
    model_key = "finbert"

    def score(self, text: str) -> ScoreResult:
        pipe = _get_pipeline()
        start = time.perf_counter()
        # truncate to the model's max sequence length to avoid overly long headlines/summaries erroring out
        raw = pipe(text[:2000], truncation=True)[0]
        latency_ms = (time.perf_counter() - start) * 1000

        scores = {entry["label"].lower(): entry["score"] for entry in raw}
        label = max(scores, key=scores.get)
        return ScoreResult(
            label=label,
            positive=scores.get("positive", 0.0),
            negative=scores.get("negative", 0.0),
            neutral=scores.get("neutral", 0.0),
            latency_ms=latency_ms,
        )
