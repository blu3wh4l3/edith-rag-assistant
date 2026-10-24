from fastapi import APIRouter
from src.api.schemas import SearchRequest, SearchResponse
from src.search.query import semantic_search

search_router = APIRouter()


@search_router.post("/search", response_model=SearchResponse)
def search(request: SearchRequest):
    final_results = semantic_search(
        query=request.query,
        vuln_type=request.vuln_type,
        top_k=request.top_k,
        content_type=request.content_type,
    )
    return {"results": final_results}
