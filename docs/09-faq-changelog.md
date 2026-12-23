# 09. FAQ, asyncio и чейнджлог

Источники:
- <https://vkbottle.readthedocs.io/ru/latest/tutorial/faq/>
- <https://vkbottle.readthedocs.io/ru/latest/tutorial/recommended-ide/>
- <https://vkbottle.readthedocs.io/ru/latest/whats_new/>
- <https://vkbottle.readthedocs.io/ru/latest/whats_new/4.0/>
- <https://vkbottle.readthedocs.io/ru/latest/whats_new/4.1/>
- <https://vkbottle.readthedocs.io/ru/latest/whats_new/4.2/>
- <https://vkbottle.readthedocs.io/ru/latest/whats_new/4.3/>

## Asyncio

- Coroutine — функция, которая должна вызываться через **await**.
- **await** пишется только внутри **async** функций.
- Перед вызовом async-функции нужен `await`, иначе она не запустится (вернётся coroutine object).

```python
import asyncio

async def get_banana() -> str:
    return "banana"

async def main():
    print(get_banana())  # <coroutine object get_banana at 0x...>
    print(await get_banana())  # banana

asyncio.run(main())
```

Плохо / хорошо:

```python
# bad
async def foo() -> str:
    return "foo"


def main():
    print(await foo()) # SyntaxError: 'await' outside async function


main()
```

```python
# bad
async def main():
    print("main")

await main()  # SyntaxError: 'await' outside function
```

```python
# good
import asyncio

async def foo() -> str:
    return "foo"


async def main():
    print(await foo())


asyncio.run(main())
```

### Блокировки

Блокирующие функции — функции без `await`. Если надолго заблокировать выполнение, бот зависнет. Частая проблема — `time.sleep()`; в async-функциях нужен `asyncio.sleep()`.

```python
# bad
time.sleep(10)
```

```python
# good
await asyncio.sleep(10)
```

Также опасны синхронные HTTP-библиотеки: `requests`, `urllib3`, `vk_api` и т.п. Используйте `aiohttp` или встроенный `AiohttpClient`.

```python
# bad
async def send_httpbin_get() -> dict[str, Any]:
    r = requests.get('http://httpbin.org/get')
    if r.status_code == 200:
        js = r.model_dump_json()
        return js
```

```python
# good, recommended
# see https://vkbottle.rtfd.io/ru/latest/low-level/http-client/
from vkbottle.http import AiohttpClient

async def send_httpbin_get() -> dict[str, Any]:
    http_client = AiohttpClient()
    return await http_client.request_json('http://httpbin.org/get')
```

```python
# good
import aiohttp

async def send_httpbin_get() -> dict[str, Any]:
    async with aiohttp.ClientSession() as session:
        async with session.get('http://httpbin.org/get') as r:
            if r.status == 200:
                js = await r.json()
                return js
```

## Методы API

Всё, что есть в официальной документации VK (<https://dev.vk.ru/reference>). Синтаксис, параметры и ошибки аналогичны, но методы пишутся в **snake_case**, а не **camelCase**.

```python
from vkbottle.api import API

api = API("token")

# https://api.vk.ru/method/account.ban
await api.account.ban(owner_id=1)

# https://api.vk.ru/method/account.getBanned
await api.account.get_banned(offset=0, count=1)
```

Все официальные методы, ответы и ошибки типизированы. Рекомендуется использовать IDE с подсказками и тайпхинты.

## Токены

- Токен пользователя проще всего получить через <https://vkhost.github.io>.
- Токен бота (сообщества) — в настройках сообщества; у бота доступны не все методы, что у пользовательского токена. Быстрый старт: <https://dev.vk.ru/api/bots/getting-started>.

## Как отправить метод, которого нет во фреймворке

Использовать `API.request`, `Bot.api.request` или `Message.ctx_api.request`. Возвращается словарь с JSON-ответом, а не типизированный объект.

```python
import asyncio

from vkbottle.api import API

api = API("token")

async def main():
    await api.request("users.get", {})  # Single request

    # Multiple request for one session
    async for response in api.request_many(
        [api.APIRequest("users.get", {}), api.APIRequest("groups.get", {})]
    ):
        print(response)

asyncio.run(main())
```

У бота `API` уже встроен, инициализировать его не надо:

```python
import asyncio

from vkbottle.bot import Bot

bot = Bot("token")

async def main():
    print(await bot.api.request("users.get", {}))  # Single request

    # Multiple request for one session
    async for response in bot.api.request_many(
        [bot.api.APIRequest("users.get", {}), bot.api.APIRequest("groups.get", {})]
    ):
        print(response)

asyncio.run(main())
```

Через `Message.ctx_api`:

```python
from vkbottle.bot import Bot, Message

bot = Bot(token="token")
admin_ids = [1, 100]

@bot.on.message(text="админы")
async def who_admins(message: Message):
    admins = [f"{adm.first_name} {adm.last_name}" for adm in (await message.ctx_api.users.get(admin_ids))]
    print((await message.ctx_api.request("users.get", {"user_ids": admin_ids})))
    await message.answer(f"Администраторы этого бота: {' '.join(admins)}")

bot.run_forever()
```

## `pydantic.error_wrappers.ValidationError`

Объекты типизированы по схеме VK API (<https://github.com/VKCOM/vk-api-schema>), которая обновляется без предупреждений. При ошибке валидации попробуйте обновить типы:

```bash
pip install git+https://github.com/vkbottle/types -U
```

Если не помогло — писать issue в **vkbottle** (не в types) или в чат ВК/Telegram.

## Рекомендуемые IDE

- VS Code (с расширением Pylance);
- PyCharm.

## Изменения версий

### 4.0

- Мидлвари: `pre`/`post` больше не принимают аргумент `message`; доступ через `self.event`, тип указывается в дженерике.
- Рулзы: аргумент `message` переименован в `event`.
- `CodeException`: код ошибки указывается в квадратных скобках (`VKAPIError[code]`).

```python
async def main():
    try:
        await api.users.get(user_ids=["123456789"])
    except VKAPIError[5]:
        print("Ой, неверный ключ доступа.")
    except VKAPIError[30]:
        print("Ой, у пользователя закрытый профиль.")
    except VKAPIError as e:
        print(f"Произошла ошибка {e.code}.")
```

- Добавлен класс `User` (юзерботы).

### 4.1

- У `Message` появился атрибут `mention` (объект `Mention` с `id` и `text`). Если сообщение начинается с упоминания и `message_view.replace_mention = True`, упоминание удаляется, данные пишутся в `Message.mention`.
- Новое правило `MentionRule`; для его использования `message_view.replace_mention` должен быть `True`.

```python
bot.labeler.message_view.replace_mention = True

@bot.on.message(mention=True)
async def mention_handler(message: Message):
    await message.answer(f'Привет!')
```

### 4.2

- Параметры вроде `user_id` или `peer_id` удалены из `Message.answer()`. `Message.answer()` — ответ на текущее сообщение; для ответа на другое используйте `API.messages.send`.
- Встроенная поддержка Callback API.

### 4.3

- `Message.get_full_message()` — получает полное сообщение из беседы по `conversation_message_id`; полезно для работы с вложениями (рабочие `access_key`). Обновляет текущий объект и возвращает его.
- `Message.get_attachment_strings()` — вложения в виде строк для отправки; желательно использовать вместе с `Message.get_full_message()`.
- `Message.reply_message` и `Message.fwd_messages` заменяются на новый объект `ForeignMessageMin` (имеет одинаковые с `Message` шорткаты).
- Все объекты в `vkbottle-types` теперь неизменяемы, хешируемы и могут использоваться в `set`.
