from fastapi import APIRouter, HTTPException

from app.core.parser import parse_query
from app.core.responses import get_response
from app.schemas.query import QueryRequest, QueryResponse

router = APIRouter()


@router.get("/categories")
def get_categories():
    from app.core.grammar import get_category_map
    return sorted(set(get_category_map().values()))


@router.post("/query", response_model=QueryResponse)
def submit_query(req: QueryRequest):
    result = parse_query(req.text)
    if result is None or not result.matched:
        raise HTTPException(status_code=404, detail="Could not classify your query")

    response = get_response(result.category)
    if response is None:
        response = get_response("general")

    return QueryResponse(
        category=result.category,
        response=response or "Sorry, I could not find an appropriate response.",
        confidence=result.confidence,
    )
