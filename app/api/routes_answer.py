from __future__ import annotations

from fastapi import APIRouter

from app.api.runtime import get_answer_service
from app.domain.schemas import RagAnswerRequest, RagAnswerResponse, RagCitationSchema

router = APIRouter()


@router.post("/answer", response_model=RagAnswerResponse)
def answer_question(payload: RagAnswerRequest) -> RagAnswerResponse:
    answer = get_answer_service().answer(payload.question, topic=payload.topic, top_k=payload.top_k)
    return RagAnswerResponse(
        question=answer.question,
        topic=answer.topic,
        answer=answer.answer,
        citations=[RagCitationSchema(**citation.__dict__) for citation in answer.citations],
        confidence=answer.confidence,
        source_count=answer.source_count,
    )
