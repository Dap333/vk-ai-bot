from __future__ import annotations

import logging

from vkbottle import GroupEventType, VKAPIError
from vkbottle.bot import Bot, Message
from vkbottle_types.events.bot_events import GroupJoin

from ai_assistant import AIAssistant
from config import VK_TOKEN, WELCOME_TEMPLATE

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logging.getLogger("vkbottle").setLevel(logging.INFO)
for _http_logger in ("httpx", "httpx2", "openai"):
    logging.getLogger(_http_logger).setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

bot = Bot(token=VK_TOKEN)
ai = AIAssistant()

MAX_MESSAGE_LENGTH = 4000
FALLBACK_REPLY = "Извините, не получилось получить ответ от AI. Попробуйте чуть позже."
NON_TEXT_REPLY = "Я пока умею отвечать только на текстовые сообщения. Напишите вопрос текстом 🙂"


def split_text(text: str, limit: int = MAX_MESSAGE_LENGTH) -> list[str]:
    """Разбивает длинный текст на части, чтобы уложиться в лимит сообщения VK."""
    text = text.strip()
    if not text:
        return []
    if len(text) <= limit:
        return [text]

    chunks: list[str] = []
    while text:
        if len(text) <= limit:
            chunks.append(text)
            break
        cut = text.rfind("\n", 0, limit)
        if cut < limit // 2:
            cut = text.rfind(" ", 0, limit)
        if cut < limit // 2:
            cut = limit
        chunks.append(text[:cut].strip())
        text = text[cut:].strip()
    return chunks


@bot.on.raw_event(GroupEventType.GROUP_JOIN, dataclass=GroupJoin)
async def on_group_join(event: GroupJoin) -> None:
    """Приветствует нового подписчика сообщества (событие group_join)."""
    user_id = event.object.user_id
    name = "друг"
    try:
        users = await bot.api.users.get(user_ids=[user_id])
        if users and users[0].first_name:
            name = users[0].first_name
    except Exception as exc:  # noqa: BLE001 — приветствие должно уйти даже без имени
        logger.warning("Не удалось получить имя пользователя %s: %s", user_id, exc)

    try:
        text = WELCOME_TEMPLATE.format(name=name)
    except (KeyError, ValueError):
        logger.warning("Некорректный WELCOME_TEMPLATE, используется текст по умолчанию")
        text = (
            f"Привет, {name}! Добро пожаловать в наше сообщество 👋\n\n"
            "Я — AI-помощник сообщества. Напишите мне любой вопрос, и я постараюсь помочь!"
        )

    try:
        await bot.api.messages.send(peer_id=user_id, message=text, random_id=0)
        logger.info("Приветствие отправлено новому подписчику %s", user_id)
    except VKAPIError as exc:
        logger.warning(
            "Не удалось отправить приветствие пользователю %s: %s %s",
            user_id,
            exc.code,
            exc.error_msg,
        )


@bot.on.message()
async def on_message(message: Message) -> None:
    """Отвечает на входящие сообщения через AI-помощника."""
    if message.out or message.from_id < 0:
        return

    text = (message.text or "").strip()
    if not text:
        await message.answer(NON_TEXT_REPLY)
        return

    try:
        answer = await ai.ask(message.peer_id, text)
    except Exception:  # noqa: BLE001 — бот не должен падать из-за ошибки AI
        logger.exception("Ошибка при запросе к AI (peer_id=%s)", message.peer_id)
        await message.answer(FALLBACK_REPLY)
        return

    for chunk in split_text(answer):
        await message.answer(chunk)
    logger.info("Ответ AI отправлен peer_id=%s", message.peer_id)


if __name__ == "__main__":
    logger.info("Запуск бота через LongPoll API...")
    bot.on_shutdown.append(ai.close())
    bot.run()
