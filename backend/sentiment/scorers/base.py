from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ScoreResult:
    label: str  # "positive" | "negative" | "neutral"
    positive: float
    negative: float
    neutral: float
    latency_ms: float

    @property
    def compound(self) -> float:
        return self.positive - self.negative


class Scorer(ABC):
    """Common interface implemented by both FinBERTScorer and CohereScorer.

    Keeping both scorers behind this interface is what lets the pipeline and
    the benchmark harness treat them interchangeably.
    """

    model_key: str

    @abstractmethod
    def score(self, text: str) -> ScoreResult:
        raise NotImplementedError

    def is_available(self) -> bool:
        return True
