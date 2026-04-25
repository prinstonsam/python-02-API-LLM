from app.db.models import ChatMessage
from app.repositories.chat_messages import ChatMessagesRepo
from app.services.openrouter_client import OpenRouterClient


class ChatUseCase:
    def __init__(self, messages_repo: ChatMessagesRepo, llm: OpenRouterClient) -> None:
        self._messages = messages_repo
        self._llm = llm

    async def ask(
        self,
        user_id: int,
        prompt: str,
        system: str | None = None,
        max_history: int = 10,
        temperature: float = 0.7,
    ) -> str:
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})

        history = await self._messages.last_n(user_id, max_history)
        messages.extend({"role": m.role, "content": m.content} for m in history)
        messages.append({"role": "user", "content": prompt})

        await self._messages.add(user_id=user_id, role="user", content=prompt)

        answer = await self._llm.chat(messages, temperature=temperature)

        await self._messages.add(user_id=user_id, role="assistant", content=answer)
        return answer

    async def history(self, user_id: int, limit: int = 100) -> list[ChatMessage]:
        return await self._messages.list_for_user(user_id, limit=limit)

    async def clear(self, user_id: int) -> int:
        return await self._messages.delete_all(user_id)
