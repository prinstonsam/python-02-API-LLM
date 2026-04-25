from collections.abc import AsyncIterator
from functools import lru_cache

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import decode_token
from app.db.session import AsyncSessionLocal
from app.repositories.chat_messages import ChatMessagesRepo
from app.repositories.users import UsersRepo
from app.services.openrouter_client import OpenRouterClient
from app.usecases.auth import AuthUseCase
from app.usecases.chat import ChatUseCase

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


async def get_session() -> AsyncIterator[AsyncSession]:
    async with AsyncSessionLocal() as session:
        yield session


def get_users_repo(session: AsyncSession = Depends(get_session)) -> UsersRepo:
    return UsersRepo(session)


def get_messages_repo(session: AsyncSession = Depends(get_session)) -> ChatMessagesRepo:
    return ChatMessagesRepo(session)


@lru_cache(maxsize=1)
def get_llm_client() -> OpenRouterClient:
    return OpenRouterClient(
        api_key=settings.openrouter_api_key,
        base_url=settings.openrouter_base_url,
        model=settings.openrouter_model,
        site_url=settings.openrouter_site_url,
        app_name=settings.openrouter_app_name,
    )


def get_auth_uc(repo: UsersRepo = Depends(get_users_repo)) -> AuthUseCase:
    return AuthUseCase(repo)


def get_chat_uc(
    repo: ChatMessagesRepo = Depends(get_messages_repo),
    llm: OpenRouterClient = Depends(get_llm_client),
) -> ChatUseCase:
    return ChatUseCase(repo, llm)


def get_current_user_id(token: str = Depends(oauth2_scheme)) -> int:
    try:
        payload = decode_token(token)
        return int(payload["sub"])
    except (ValueError, KeyError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
