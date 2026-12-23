from __future__ import annotations

import asyncio
import logging

from openai import AsyncOpenAI

from config import (
    AI_BASE_URL,
    AI_HISTORY_LIMIT,
    AI_MAX_TOKENS,
    AI_MODEL,
    AI_REASONING_EFFORT,
    AI_REQUEST_TIMEOUT,
    AI_TEMPERATURE,
    PROXYAPI_KEY,
    SYSTEM_PROMPT,
)

logger = logging.getLogger(__name__)


class AIAssistant:
    """Диалоговый помощник через ProxyAPI (OpenAI-совместимый API).

    История переписки хранится в оперативной памяти отдельно для каждого peer_id.
    """

    def __init__(self) -> None:
        self._client = AsyncOpenAI(
            api_key=PROXYAPI_KEY,
            base_url=AI_BASE_URL,
            timeout=AI_REQUEST_TIMEOUT,
        )
        self._history: dict[int, list[dict[str, str]]] = {}
        self._locks: dict[int, asyncio.Lock] = {}
        self._semaphore = asyncio.Semaphore(5)

    def _lock_for(self, peer_id: int) -> asyncio.Lock:
        lock = self._locks.get(peer_id)
        if lock is None:
            lock = asyncio.Lock()
            self._locks[peer_id] = lock
        return lock

    @staticmethod
    def _trim_history(history: list[dict[str, str]]) -> None:
        limit = AI_HISTORY_LIMIT
        if limit <= 0:
            history.clear()
            return
        if len(history) > limit:
            del history[: len(history) - limit]
        # История должна начинаться с реплики пользователя
        while history and history[0]["role"] != "user":
            history.pop(0)

    async def ask(self, peer_id: int, user_text: str) -> str:
        lock = self._lock_for(peer_id)
        async with lock:
            previous = self._history.get(peer_id, [])
            new_history = [*previous, {"role": "user", "content": user_text}]
            self._trim_history(new_history)

            request_messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                *new_history,
            ]
            kwargs: dict = {
                "model": AI_MODEL,
                "messages": request_messages,
                "temperature": AI_TEMPERATURE,
                "max_tokens": AI_MAX_TOKENS,
            }
            if AI_REASONING_EFFORT:
                kwargs["reasoning_effort"] = AI_REASONING_EFFORT

            async with self._semaphore:
                response = await self._client.chat.completions.create(**kwargs)

            content = (response.choices[0].message.content or "").strip()
            if not content:
                raise RuntimeError("Модель вернула пустой ответ")

            new_history.append({"role": "assistant", "content": content})
            self._trim_history(new_history)
            self._history[peer_id] = new_history

            usage = getattr(response, "usage", None)
            if usage is not None:
                logger.info(
                    "AI-ответ peer_id=%s: prompt_tokens=%s, completion_tokens=%s",
                    peer_id,
                    getattr(usage, "prompt_tokens", "?"),
                    getattr(usage, "completion_tokens", "?"),
                )
            return content

    async def close(self) -> None:
        await self._client.close()
