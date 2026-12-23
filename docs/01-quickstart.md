# 01. Быстрый старт: API и первый бот

Источники:
- <https://vkbottle.readthedocs.io/ru/latest/tutorial/first-bot/>
- <https://vkbottle.readthedocs.io/ru/latest/low-level/api/>
- <https://vkbottle.readthedocs.io/ru/latest/low-level/exception_handling/code-exception/>

## Работа с API

Для начала работы с API импортируется объект `vkbottle.API`:

```python
from vkbottle import API
```

`API` — готовый инструмент для запросов к API ВКонтакте с полной типизацией (типы из `vkbottle/types`).
Для вызова метода используется `await` (асинхронность Python).

Инициализация: строка-токен или список строк-токенов (автоматически конвертируются в token-generator).

Базовый шаблон асинхронного запуска:

```python
import asyncio

async def main():
    ...
    
asyncio.run(main())
```

Пример запроса:

```python
api = API("token")
await api.wall.post(message="#vkbottle прекрасен!")
```

Итоговый рабочий пример:

```python
import asyncio

from vkbottle import API

async def main():
    api = API("token")
    await api.wall.post(message="#vkbottle прекрасен!")

asyncio.run(main())
```

### Параметры `API`

- **token** — токен сообщества/пользователя или генератор токенов;
- **ignore_error** — игнорировать ошибки VK API;
- **http_client** — клиент для запросов;
- **request_rescheduler** — решедулер запросов.

### Именование методов

Все методы в vkbottle пишутся **snake_case**: например, `messages.getById` → `api.messages.get_by_id`.

```python
from vkbottle import API

# ...
api = API(token="token")
await api.messages.send(peer_id=1, message="Привет Павел Дуров!")
```

### Captcha-хендлер

Должен решить капчу и вернуть её код:

```python
from vkbottle import CaptchaError

bot = ...

async def captcha_handler(e: CaptchaError):
    ...
    return code

bot.api.add_captcha_handler(captcha_handler)
```

### Ошибки API (кратко; подробнее в 04-handling.md)

```python
from vkbottle import VKAPIError
```

```python
try:
    await api.wall.post()
except VKAPIError as e:
    print("Возникла ошибка", e.code)
```

`CodeException` имеет generic-подобный синтаксис, код указывается в квадратных скобках. `VKAPIError` — базовое исключение для ошибок API:

```python
class MyCodeError(CodeException):
    pass

try:
    raise MyCodeError[1]("Error description")
except MyCodeError[1]:
    print("Error with code 1 appeared")
except MyCodeError[2, 3]:
    print("Error with code 2 or 3 appeared")
except MyCodeError as e:  # Ошибка с любым кодом
    print(f"Error with code {e.code} appeared")
```

## Первый бот

Примечание сайта: если не хочется использовать high-level инструменты, можно использовать low-level Polling или писать логику на запросах к API вручную.

Импорт `Bot`:

```python
from vkbottle.bot import Bot
```

Внимание: **`Bot` — это класс исключительно для групп** (сообществ). Для юзербота см. `vkbottle.user` (раздел 03).

Инициализация: обязателен `token` **или** `api`.

```python
# Инициализация токеном
bot = Bot(token="token")
# (или) Инициализация с апи
bot = Bot(api=api)
```

Хендлеры добавляются через labeler: `bot.labeler` или `bot.on` (`.on` — для красоты и традиционного legacy из второй версии).

```python
from vkbottle.bot import Bot, Message

bot = Bot(token="token")

@bot.on.message(text="Привет")
async def hi_handler(message: Message):
    users_info = await bot.api.users.get(message.from_id)
    await message.answer("Привет, {}".format(users_info[0].first_name))

bot.run_forever()
```

Разбор:

- `@bot.on.message(text="Привет")` — декоратор-правило: хендлер сработает, если сообщение отвечает заданным правилам.
- Для сообщений есть 3 декоратора:
  - `.message` — обрабатывает сообщения и из бесед, и из личных переписок;
  - `.private_message` — только из личных переписок;
  - `.chat_message` — только из бесед.
- `async def hi_handler(message: Message)` — объявление хендлера; аргумент `message` вернётся в хендлер и нужен для получения информации о событии.
- `users_info = await bot.api.users.get(message.from_id)` — запрос к API за информацией о пользователе.
- `await message.answer(...)` — отправка сообщения в чат с пользователем. `answer` — шорткат для ответа на сообщение; аргументы идентичны методу `messages.send`, но не нужно указывать id чата и `random_id`.
- `bot.run_forever()` — синхронный запуск бота. Если окружение асинхронное, использовать `await run_polling()`.

Если код не работает: проверить галочки в настройках лонгпола на нужные события (в примере — новые сообщения) и сам лонгпол (стабильная версия `5.131`).

Экзампл сайта: [easy-bot](https://github.com/vkbottle/vkbottle/tree/master/examples/high-level/easy_bot.py).
