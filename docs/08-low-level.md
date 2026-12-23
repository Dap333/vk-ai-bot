# 08. Low-level: HTTP-клиент, валидаторы, токены, Callback API, зависимости

Источники:
- <https://vkbottle.readthedocs.io/ru/latest/low-level/api/>
- <https://vkbottle.readthedocs.io/ru/latest/low-level/http-client/>
- <https://vkbottle.readthedocs.io/ru/latest/low-level/api/token-generator/>
- <https://vkbottle.readthedocs.io/ru/latest/low-level/api/request-validator/>
- <https://vkbottle.readthedocs.io/ru/latest/low-level/api/response-validator/>
- <https://vkbottle.readthedocs.io/ru/latest/low-level/api/request-rescheduler/>
- <https://vkbottle.readthedocs.io/ru/latest/low-level/callback/>
- <https://vkbottle.readthedocs.io/ru/latest/tutorial/callback-bot/>
- <https://vkbottle.readthedocs.io/ru/latest/modules/>

## API (low-level)

```python
from vkbottle import API

# ...
api = API(token="token")
await api.messages.send(peer_id=1, message="Привет Павел Дуров!")
```

Параметры `API`: **token** (строка, список строк или token-generator), **ignore_error** (игнорировать ошибки VK API), **http_client**, **request_rescheduler**.

Методы пишутся snake_case: `messages.getById` → `api.messages.get_by_id`.

Captcha-хендлер:

```python
from vkbottle import CaptchaError

bot = ...

async def captcha_handler(e: CaptchaError):
    ...
    return code

bot.api.add_captcha_handler(captcha_handler)
```

## Token Generator

Лимиты VK на запросы обходятся несколькими токенами, которые автоматически распределяются на запросы. Из коробки:

- `SingleTokenGenerator` — один токен на все запросы (принимает строку);
- `ConsistentTokenGenerator` — несколько токенов поочерёдно (принимает лист строк). Лимиты VK: 25 запросов/сек для ботов, 3 запроса/сек для пользователей.

Свой генератор — на базе интерфейса `ABCTokenGenerator`: <https://github.com/vkbottle/vkbottle/blob/master/vkbottle/api/token_generator/abc.py>.

## HTTP-Client

По умолчанию используется `SingleAiohttpClient` — всегда одна и та же сессия.

Методы:

- `request_raw` — делает реквест; для aiohttp возвращает `aiohttp.ClientResponse`;
- `request_text` — возвращает `text` (строка);
- `request_json` — десериализует JSON через одну из библиотек (выбор слева направо: `json`, `ujson`, `hyperjson`, `orjson`), возвращает словарь;
- `request_content` — возвращает байты `content` (используется для скачивания медиафайлов в аплоадерах).

Параметры: `url`, `method` (HTTP-метод, напр. get), `data`, `**kwargs` (передаются как параметры запроса).

Параметры инициализации `AiohttpClient`:

- `session` — объект сессии (если не указан, создаётся новый);
- `json_processing_module` — модуль десериализации JSON (если не указан — один из доступных модулей, см. «Зависимости»);
- `optimize` — если `True`, в конструктор сессии передаются `raise_for_status=True` и `skip_auto_headers={"User-Agent"}`;
- `**session_params` — `**kwargs` в конструктор сессии (например, `headers` или `cookies`).

Пример:

```python
from vkbottle.http import AiohttpClient

# ...
http_client = AiohttpClient()
await http_client.request_text("https://google.com")
```

Свой клиент наследуется от `ABCHTTPClient` и имплементирует методы выше.

## Request Validator

Валидаторы запросов нужны, например, чтобы превращать списки в строку через запятую, как требует VK.

`TranslateFriendlyTypesRequestValidator` превращает типы Python в типы VK:

- `list` → `",".join(v)`;
- `bool` → `int(v)`;
- `dict` → `self.validate(v)`;
- `BaseModel` → `v.model_dump_json()`.

Свой валидатор:

```python
from vkbottle import API, ABCRequestValidator

class SomeRequestValidator(ABCRequestValidator):
    async def validate(self, request: dict[str, Any]): -> dict[str, Any]:
        # some stuff with request data
        return request

api = API("token")
api.request_validators.append(SomeRequestValidator())
```

## Response Validator

Валидация ответов нужна на случай, когда сервер возвращает HTML вместо JSON.

Стандартные:

- `JSONValidator` — парсит JSON самым правым парсером из списка; если вернулся необрабатываемый тип (например, `NoneType`), запускает `Request Rescheduler` до получения валидного ответа;
- `VKErrorValidator` — вызывает `VKAPIError` (от `CodeException`) при ответе с ошибкой VK.

Свой валидатор:

```python
from typing import TYPE_CHECKING, Any, NoReturn, Union

from vkbottle import API, ABCResponseValidator
from .request_rescheduler import SomeRequestRescheduler

if TYPE_CHECKING:
    from vkbottle.api import ABCAPI, API

class SomeResponseValidator(ABCResponseValidator):
    async def validate(
        self,
        method: str,
        data: dict[str, Any]:
        response: Any,
        ctx_api: "ABCAPI | API",
    ) -> Any | NoReturn:
        if "error" not in response:
            return response
        if ctx_api.ignore_errors:
            return None
        if response["error"]["error_code"] != 6:
            return response
        # Обрабатываем ошибку 6, которая возникает при слишком частых запросах
        return await SomeRequestRescheduler().reschedule(
            ctx_api, method, data, response
        )

api = API("token")
# Этот валидатор должен идти после JSONResponseValidator,
# но раньше VKAPIErrorResponseValidator, чтобы он не обработал эту ошибку
api.response_validators.insert(1, SomeResponseValidator())
```

## Request Rescheduler

Решедулеры откладывают запрос к API, не удавшийся по техническим причинам (например, ошибки серверов VK). Вызываются из валидаторов респонсов.

Решедулер имплементирует один метод — асинхронный `reschedule(ctx_api, method, data, recent_response)`:

- `ctx_api` — API, с которым выполнялся запрос;
- `method` — метод;
- `data` — переданные параметры;
- `recent_response` — ответ (например, `None`).

Пример:

```python
import asyncio
from typing import TYPE_CHECKING, Any, Union

from vkbottle import ABCRequestRescheduler

if TYPE_CHECKING:
    from vkbottle.api import ABCAPI, API

class SomeRequestRescheduler(ABCRequestRescheduler):
    def __init__(self, delay: int = 1):
        self.delay = delay

    async def reschedule(
        self,
        ctx_api: "ABCAPI | API",
        method: str,
        data: dict[str, Any]:
        recent_response: Any,
    ) -> dict[str, Any]:
        await asyncio.sleep(self.delay)
        return await ctx_api.request(method, data)
```

## Callback API

Поддержка `Callback API` реализована через абстрактный класс `ABCCallback`; `BotCallback` — готовая реализация для ботов. Методы:

- `add_callback_server` — добавляет сервер в группу VK;
- `delete_callback_server` — удаляет сервер по `server_id`;
- `edit_callback_server` — редактирует настройки сервера по `server_id`;
- `get_callback_confirmation_code` — получает код подтверждения сервера;
- `get_callback_servers` — список серверов, подключённых к сообществу;
- `get_callback_settings` — список событий сервера по `server_id`;
- `set_callback_settings` — устанавливает список событий сервера по `server_id`;
- `construct` — принимает API, конструирует с обновлённым API при каждом вызове, возвращает собственный инстанс (builder-интерфейс).

Параметры `BotCallback`:

- `url` — сервер, на который будут отправляться события;
- `title` — короткое имя сервера в настройках сообщества;
- `secret_key` — секретный ключ для проверки, что сообщение от вашего бота (по умолчанию генерируется произвольная строка);
- `api` — если не указано, получается автоматически при создании объекта;
- `group_id` — если не указано, получается автоматически при установке сервера.

Свой клиент — наследование от `ABCCallback` с имплементацией методов.

### Подключение Callback API (туториал)

Обязательно к прочтению: <https://dev.vk.ru/api/callback/getting-started>. Нужен собственный сервер с доменным именем (DDNS работать не будет) и опыт настройки веб-серверов.

1. Параметры настройки:

```python
import os

TOKEN = os.getenv("VK_TOKEN")  # ключ сообщества
url = os.getenv("VK_URL")  # url = "http://example.com/whateveryouwnant"
title = os.getenv("VK_TITLE")  # title = "server"
secret_key = os.getenv("VK_SECRET_KEY")  # опционально
```

2. Импорт `BotCallback` и настройка:

```python
from vkbottle.callback import BotCallback

callback = BotCallback(
    url = url,
    title = title
)
```

3. Инициализация бота:

```python
from vkbottle import Bot

bot = Bot(token=TOKEN, callback=callback)
```

4. Настройка сервера (`aiohttp`, `flask`, `fastapi`) и обработка событий:

```python
# event - событие, полученное от vk
await bot.process_event(event)
```

После подключения бот будет обрабатывать входящие сообщения; для остальных событий их нужно включить в настройках группы.

Пример: <https://github.com/vkbottle/vkbottle/blob/master/examples/high-level/callback_api/app.py>.

Дополнительно у `Bot`: `bot.setup_webhook()` — устанавливает сервер для Callback API в сообществе; `bot.process_event(event)` — передаёт событие в роутер.

## Кастомизация зависимостей (`modules/`)

VKBottle автоматически выбирает лучшую альтернативу стандартным библиотекам. Эти библиотеки не указаны в зависимостях — их нужно установить самостоятельно.

- **JSON** (в порядке убывания): `orjson`, `hyperjson`, `ujson`, `json`.
- **Logging** (в порядке убывания): `loguru`, `logging`. Рекомендуется `loguru`.

По умолчанию уровень логирования — `DEBUG`.

`logging`:

```python
import logging

logging.getLogger("vkbottle").setLevel(logging.INFO)
```

`loguru`:

```python
import sys

from loguru import logger

logger.remove()
logger.add(sys.stderr, level="INFO")
```

Или переменная окружения `LOGURU_LEVEL`. Отключить логирование vkbottle:

```python
from loguru import logger

logger.disable("vkbottle")
```
