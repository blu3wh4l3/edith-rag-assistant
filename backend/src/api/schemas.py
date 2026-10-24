from pydantic import BaseModel


class SearchRequest(BaseModel):
    query: str
    top_k: int = 5
    vuln_type: str | None = None
    content_type: str | None = None


class SearchResult(BaseModel):
    title: str
    source: str
    section: str
    url: str | None = None
    text: str
    bi_encoder_score: float
    cross_encoder_score: float


class SearchResponse(BaseModel):
    results: list[SearchResult]
