from pydantic import BaseModel


class QueryRequest(BaseModel):
    text: str
    session_id: str | None = None


class QueryResponse(BaseModel):
    category: str
    response: str
    confidence: float
