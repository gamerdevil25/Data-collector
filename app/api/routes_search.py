from fastapi import APIRouter, HTTPException

from app.api.runtime import get_answer_service, get_search_service
from app.domain.schemas import (
    RagAnswerRequest,
    RagAnswerResponse,
    RagCitationSchema,
    SearchQueryRequest,
    SearchResponse,
    SearchResultSchema,
)

router = APIRouter()


@router.post("/query", response_model=SearchResponse)
def search(payload: SearchQueryRequest) -> SearchResponse:
    search_service = get_search_service()
    results = search_service.search(payload.query, topic=payload.topic, top_k=payload.top_k)
    if not results:
        raise HTTPException(
            status_code=404,
            detail="No indexed results found. Ingest a topic first or pass the correct topic slug.",
        )
    return SearchResponse(results=[SearchResultSchema(**result.__dict__) for result in results])


@router.post("/answer", response_model=RagAnswerResponse)
def answer(payload: RagAnswerRequest) -> RagAnswerResponse:
    answer_service = get_answer_service()
    rag = answer_service.answer(payload.question, topic=payload.topic, top_k=payload.top_k)
    return RagAnswerResponse(
        question=rag.question,
        topic=rag.topic,
        answer=rag.answer,
        citations=[RagCitationSchema(**citation.__dict__) for citation in rag.citations],
        confidence=rag.confidence,
        source_count=rag.source_count,
    )
