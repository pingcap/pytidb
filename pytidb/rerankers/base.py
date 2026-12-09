from abc import ABC, abstractmethod

from pydantic import BaseModel


class RerankResult(BaseModel):
    index: int
    relevance_score: float


class BaseReranker(ABC):
    @abstractmethod
    def rerank(
        self,
        query: str,
        documents: list[str],
        top_n: int | None = None,
    ) -> list[RerankResult]:
        raise NotImplementedError()
