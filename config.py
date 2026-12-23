from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
# Загружаем переменные окружения из .env, лежащего рядом с проектом
load_dotenv(BASE_DIR / ".env")


def _require(name: str) -> str:
    value = (os.getenv(name) or "").strip()
    if not value:
        raise RuntimeError(
            f"Не задана переменная окружения {name}. "
            "Скопируйте .env.example в .env и заполните значения."
        )
    return value


VK_TOKEN: str = _require("VK_TOKEN")
PROXYAPI_KEY: str = _require("PROXYAPI_KEY")
VK_GROUP_ID: int = int((os.getenv("VK_GROUP_ID") or "0").strip() or 0)

AI_MODEL: str = (os.getenv("AI_MODEL") or "nvidia/nemotron-3.5-super-vl").strip()
AI_BASE_URL: str = (os.getenv("AI_BASE_URL") or "https://api.proxyapi.ru/v1").strip()
# none — отключить рассуждения (быстрее и дешевле), либо minimal / low / medium / high
AI_REASONING_EFFORT: str = (os.getenv("AI_REASONING_EFFORT") or "none").strip()
AI_TEMPERATURE: float = float((os.getenv("AI_TEMPERATURE") or "0.7").strip())
AI_MAX_TOKENS: int = int((os.getenv("AI_MAX_TOKENS") or "1000").strip())
AI_REQUEST_TIMEOUT: float = float((os.getenv("AI_REQUEST_TIMEOUT") or "60").strip())
# Сколько последних реплик (user + assistant) хранить в памяти на один peer_id
AI_HISTORY_LIMIT: int = int((os.getenv("AI_HISTORY_LIMIT") or "20").strip())

SYSTEM_PROMPT: str = (
    os.getenv("SYSTEM_PROMPT")
    or (
        "Ты — дружелюбный AI-помощник сообщества ВКонтакте. "
        "Отвечай на языке пользователя, кратко и по делу, без Markdown-разметки. "
        "Если не знаешь ответа — честно скажи об этом и не выдумывай факты."
    )
).strip()

WELCOME_TEMPLATE: str = (
    os.getenv("WELCOME_TEMPLATE")
    or (
        "Привет, {name}! Добро пожаловать в наше сообщество 👋\n\n"
        "Я — AI-помощник сообщества. Напишите мне любой вопрос, "
        "и я постараюсь помочь!"
    )
).strip()
