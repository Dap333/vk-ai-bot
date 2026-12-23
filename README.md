# VK AI-бот (vkbottle + ProxyAPI)

Бот сообщества ВКонтакте на **LongPoll API**:

- приветствует новых подписчиков сообщества (событие `group_join`);
- отвечает на входящие сообщения с помощью AI-модели `nvidia/nemotron-3.5-super-vl` через ProxyAPI;
- помнит контекст последних реплик отдельно для каждого диалога (в оперативной памяти);
- ключи доступа хранит в `.env` и загружает через `python-dotenv`.

## Структура

| Файл | Назначение |
| --- | --- |
| `bot.py` | точка входа: LongPoll-бот, приветствие новых подписчиков, ответы на сообщения |
| `ai_assistant.py` | запросы к ProxyAPI через `AsyncOpenAI`, история диалогов |
| `config.py` | загрузка `.env` через `python-dotenv`, настройки |
| `requirements.txt` | зависимости |
| `.env` | реальные ключи (не коммитить) |
| `.env.example` | шаблон `.env` |
| `docs/` | конспект документации vkbottle |

## Настройка

1. Зависимости уже установлены в `venv`. При необходимости:

   ```powershell
   .\venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

2. В `.env` заполнены:

   - `VK_TOKEN` — токен сообщества;
   - `PROXYAPI_KEY` — ключ ProxyAPI;
   - `AI_MODEL` — `nvidia/nemotron-3.5-super-vl`;
   - `AI_BASE_URL` — `https://api.proxyapi.ru/v1`.

   Реальные ключи в репозиторий не попадают: `.env` указан в `.gitignore`.

3. В сообществе включён LongPoll и нужные события. Для группы `244477038` через API уже включены:
   - `message_new` — входящие сообщения;
   - `group_join` — новые подписчики.

   Если переносите проект в другое сообщество, включите эти галочки в настройках:
   `Управление -> Работа с API -> LongPoll API -> Типы событий`
   (либо вызовите `groups.setLongPollSettings` с `message_new=1`, `group_join=1`, `enabled=1`).

## Запуск

```powershell
.\venv\Scripts\python.exe bot.py
```

Бот запускается через `bot.run()` (LongPoll API; в vkbottle 4.11 `run_forever` устарел) и работает, пока процесс не остановлен.

## Как это работает

- **Новый подписчик**: приходит событие `group_join`; бот получает имя пользователя через `users.get` и отправляет приветствие в личные сообщения. Если пользователь запретил сообщения от сообщества, ошибка логируется, бот продолжает работу.
- **Входящее сообщение**: `message_new` → `@bot.on.message()` → `AIAssistant.ask(peer_id, text)` → `POST https://api.proxyapi.ru/v1/chat/completions` → ответ частями (до 4000 символов) через `message.answer()`.
- **Память**: последние `AI_HISTORY_LIMIT` реплик (по умолчанию 20) на каждый `peer_id`; при перезапуске бота история очищается.
- **Рассуждения модели**: по умолчанию `AI_REASONING_EFFORT=none` — модель отвечает без длинных reasoning-токенов (быстрее и дешевле). Можно поставить `minimal`/`low`/`medium`/`high`.
- **Ошибки AI**: бот не падает, а отвечает пользователю заглушкой и пишет ошибку в лог.

## Проверка

```powershell
# Импорт и проверка конфигурации/разбивки текста
.\venv\Scripts\python.exe -c "import bot; print(len(bot.split_text('a'*9000)))"

# Проверить AI без VK
.\venv\Scripts\python.exe -c "import asyncio; from ai_assistant import AIAssistant; async def m(): a=AIAssistant(); print(await a.ask(1, 'Привет! Кто ты?')); await a.close(); asyncio.run(m())"
```

## Если что-то не работает

- `Не задана переменная окружения ...` — проверьте `.env` рядом с `bot.py`.
- AI отвечает заглушкой — смотрите лог: неверный `PROXYAPI_KEY`, закончился баланс ProxyAPI или недоступна модель.
- Приветствие не приходит — проверьте, что в LongPoll включено событие `group_join`, а пользователь разрешил сообщения сообщества. Факт включения события можно проверить через `groups.getLongPollSettings`.
- Документация vkbottle по LongPoll и обработке событий — в `docs/07-longpoll.md` и `docs/04-handling.md`.
