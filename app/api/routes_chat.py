from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import get_chat_uc, get_current_user_id
from app.core.errors import ExternalServiceError
from app.schemas.chat import ChatMessageOut, ChatRequest, ChatResponse
from app.usecases.chat import ChatUseCase

router = APIRouter()


@router.post("", response_model=ChatResponse)
async def chat(
    payload: ChatRequest,
    user_id: int = Depends(get_current_user_id),
    uc: ChatUseCase = Depends(get_chat_uc),
) -> ChatResponse:
    try:
        answer = await uc.ask(
            user_id=user_id,
            prompt=payload.prompt,
            system=payload.system,
            max_history=payload.max_history,
            temperature=payload.temperature,
        )
    except ExternalServiceError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return ChatResponse(answer=answer)


@router.get("/history", response_model=list[ChatMessageOut])
async def history(
    limit: int = Query(default=100, ge=1, le=500),
    user_id: int = Depends(get_current_user_id),
    uc: ChatUseCase = Depends(get_chat_uc),
) -> list[ChatMessageOut]:
    items = await uc.history(user_id=user_id, limit=limit)
    return [ChatMessageOut.model_validate(item) for item in items]


@router.delete("/history", status_code=status.HTTP_204_NO_CONTENT)
async def clear_history(
    user_id: int = Depends(get_current_user_id),
    uc: ChatUseCase = Depends(get_chat_uc),
) -> None:
    await uc.clear(user_id=user_id)
