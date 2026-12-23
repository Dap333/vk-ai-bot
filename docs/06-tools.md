# 06. Дополнительные инструменты (tools)

Источники:
- <https://vkbottle.readthedocs.io/ru/latest/tools/loop-wrapper/>
- <https://vkbottle.readthedocs.io/ru/latest/tools/waiter-machine/>
- <https://vkbottle.readthedocs.io/ru/latest/tools/storage/>
- <https://vkbottle.readthedocs.io/ru/latest/tools/message-event/>
- <https://vkbottle.readthedocs.io/ru/latest/tools/vkscript/>
- <https://vkbottle.readthedocs.io/ru/latest/tools/auth/>

## LoopWrapper

`LoopWrapper` контролирует event loop для работы с `asyncio` и хранит основные таски, `startup` и `shutdown`, которые исполняются при запуске event loop через `run_forever`.

### Таски

```python
from vkbottle import LoopWrapper

async def my_task():
    ...

lw = LoopWrapper()
lw.add_task(my_task())
lw.run()
```

### `on_startup` и `on_shutdown`

Списки с корутинами: `on_startup` запускаются перед запуском event loop, `on_shutdown` — при остановке.

```python
from vkbottle import LoopWrapper

async def startup_task():
    print("This is startup")

async def shutdown_task():
    print("This is shutdown")

lw = LoopWrapper()
lw.on_startup.append(startup_task())
lw.on_shutdown.append(shutdown_task())
lw.run()
```

### `interval`

Шаблон для периодических тасков:

```python
from vkbottle import LoopWrapper

lw = LoopWrapper()

@lw.interval(seconds=10)
async def repeated_task():
    print("I'll print this every 10 seconds!")

lw.run()
```

### `timer`

Отложенный таск:

```python
from vkbottle import LoopWrapper

lw = LoopWrapper()

@lw.timer(seconds=10)
async def delayed_task():
    print("I'll print this after 10 seconds!")

lw.run()
```

Внимание: если используете `LoopWrapper` вместе с `Bot`, у `Bot` уже есть свой `LoopWrapper` — `bot.loop_wrapper`, он запускается при `bot.run_forever()`.

## WaiterMachine

Waiter Machine — для быстрых воронок без потери скоупа (быстрые стейты). В отличие от State Dispenser, состояния нигде не сериализуются, поэтому не подходит для сложных стейтов, где важна консистентность (например, транзакции) или долгосрочное хранение.

```python
from vkbottle.bot import Bot, Message
from vkbottle.tools import WaiterMachine

bot = Bot("...")
wm = WaiterMachine()

@bot.on.message(text="/wm")
async def greeting(message: Message):
    await message.answer("Как тебя зовут?")
    # Следующая строчка остановит выполнение хендлера,
    # и исполнение пойдет дальше только когда будет получено
    # сообщение соответствующее заданным правилам
    # (в данном случае просто от того же пользователя)
    m, _ = await wm.wait(bot.on.message_view, message)
    await message.answer(f"Привет, {m.text.capitalize()}! Будем знакомы.")

bot.run_forever()
```

`.wait` возвращает кортеж из двух элементов: объект события, разрешившего ожидание, и контекст, сформированный при обработке.

Можно передать правила и `default_behaviour`:

```python
await message.answer("Напиши мне твой номер телефона")
m, ctx = await wm.wait(bot.on.message_view, message, RegexRule(PHONE_NUMBER_REGEX), default_behaviour="Неверный формат, напиши еще раз в правильном формате")
```

`default_behaviour` принимает Callable (куда придёт событие) либо любой другой объект, который будет передан в return manager активного view (в примере строка отправится как сообщение).

`expiration` принимает `timedelta` или `int` (секунды): если ивент придёт позже `start_ts + expiration`, будет вызван `drop`, и ивент обработается в обычном view. Метод `.drop` сбрасывает ожидание ивента по идентификатору.

## Storage

Хранилища хранят информацию в формате `ключ: значение`. Методы всех хранилищ: `get(key)`, `set(key, value)`, `delete(key)`, `contains(key)`.

- `CtxStorage` — контекстное хранилище, доступно из коробки из любого места кода. Пример: <https://github.com/vkbottle/vkbottle/tree/master/examples/low-level/ctx_storage_example.py>.
- Своё хранилище: наследоваться от `ABCStorage` и имплементировать `get`, `set`, `delete`, `contains`.

## MessageEvent (callback-кнопки)

```python
from vkbottle import GroupEventType
from vkbottle.bot import MessageEvent

@bot.on.raw_event(GroupEventType.MESSAGE_EVENT, dataclass=MessageEvent)
async def handle_message_event(event: MessageEvent):
    await event.show_snackbar("Сейчас я исчезну")
```

- Никакого `object`: всё находится в `event`, включая `group_id`.
- Поддержка всех генераторов `event-data` соответствующими функциями.
- Поддержка рулзов, связанных с `payload`.
- Есть также `message_edit` и `message_send`.

Старый способ:

```python
from vkbottle import GroupEventType, GroupTypes, ShowSnackbarEvent

@bot.on.raw_event(GroupEventType.MESSAGE_EVENT, dataclass=GroupTypes.MessageEvent)
async def handle_message_event(event: GroupTypes.MessageEvent):
    await event.ctx_api.messages.send_message_event_answer(
        event_id=event.object.event_id,
        user_id=event.object.user_id,
        peer_id=event.object.peer_id,
        event_data=ShowSnackbarEvent(text="Сейчас я исчезну").model_dump_json(),
    )
```

Пример: <https://github.com/vkbottle/vkbottle/tree/master/examples/high-level/callback_buttons.py>.

## Vkscript Converter

`vkscript` превращает функцию, работающую с API, в код `VKScript`:

```python
from vkbottle import vkscript

@vkscript
def my_execute(api, user_ids=()):
    message_ids = []
    for user_id in user_ids:
        user = api.users.get(user_ids=user_id)[0]
        message_ids.append(api.messages.send(message=f"{user.first_name}, спасибо что зашел на чай", random_id=0, peer_id=user_id))
    return message_ids

# далее вызывая эту функцию вы можете использовать ее ответ в качестве кода для execute
await api.execute(code=my_execute(user_ids=[10, 11, 12]))
```

## UserAuth

Инструмент для получения токена пользователя по логину и паролю. Внимание: ответственность за блокировку аккаунтов — на пользователе (см. `high-level/user/`).

```python
from vkbottle import UserAuth

login = "89012345678"
password = "qwerty123"

async def main():
    token = await UserAuth().get_token(login, password)
```

По умолчанию используется мобильное приложение VK; другое приложение — через `client_id` и `client_secret` в конструктор `UserAuth`. По умолчанию токен запрашивается с определённым списком прав; переопределить — параметр `scope` в `get_token`.

Права (`UserPermission.*`) и значения по умолчанию:

| Право | Описание | По умолчанию |
| --- | --- | --- |
| `notify` | уведомления | ✗ |
| `friends` | друзья | ✓ |
| `photos` | фотографии | ✓ |
| `audio` | аудиозаписи | ✗ |
| `video` | видеозаписи | ✓ |
| `stories` | истории | ✓ |
| `pages` | wiki-страницы | ✓ |
| `menu` | ссылка на приложение в меню слева | ✗ |
| `wallmenu` | быстрая публикация на стенах (устаревший параметр) | ✗ |
| `status` | статус пользователя | ✓ |
| `notes` | заметки | ✓ |
| `messages` | расширенные методы работы с сообщениями | ✗ |
| `wall` | обычные и расширенные методы работы со стеной | ✓ |
| `ads` | расширенные методы рекламного API | ✓ |
| `offline` | доступ к API в любое время | ✓ |
| `docs` | документы | ✓ |
| `groups` | группы пользователя | ✓ |
| `notifications` | оповещения об ответах | ✓ |
| `stats` | статистика групп и приложений | ✓ |
| `email` | email | ✓ |
| `adsweb` | кабинет рекламной сети | ✓ |
| `leads` | рекламные акции | ✗ |
| `exchange` | кабинет биржи рекламы | ✓ |
| `market` | товары | ✓ |
| `phone_number` | номер телефона | ✗ |

Пример с нужными правами:

```python
from vkbottle import UserAuth, UserPermission

login = "89012345678"
password = "qwerty123"

async def main():
    token = await UserAuth().get_token(login, password, scope=[UserPermission.photos, UserPermission.video])
```

Капча, SMS/2FA и ошибки при получении токена:

```python
from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, cast
from urllib.parse import parse_qs, urlparse

from vkbottle import APIAuthError, AuthError, CaptchaError, UserAuth

if TYPE_CHECKING:
    from typing import Optional, Union

login = "89012345678"
password = "qwerty123"


async def main():
    user_auth = UserAuth()

    auth_code: bool | str = True
    captcha_sid: str | None = None
    captcha_key: str | None = None

    while True:
        try:
            token = await user_auth.get_token(
                login,
                password,
                auth_code=auth_code,
                captcha_sid=captcha_sid,
                captcha_key=captcha_key
            )
            break
        except CaptchaError as error:
            captcha_sid = error.captcha_sid
            captcha_key = input(f"Open url '{error.captcha_img}' in browser and enter captcha code: ")
        except APIAuthError as error:
            if error.validation_type == "2fa_sms":
                validation_sid = cast(str, error.validation_sid)
                await user_auth.validate_phone(validation_sid)
                auth_code = input("Enter code from SMS: ")
                continue

            if error.validation_type == "2fa_app":
                print(f"Enter code from 2FA app here: {error.redirect_uri}")
                oauth_url = input("Enter OAuth URL from VK after signin in: ")
                parsed_url = urlparse(url=oauth_url)
                token = parse_qs(parsed_url.fragment)["access_token"][0]
                break

            print(error.error_description)
            return
        except AuthError as error:
            print(error.error_description)
            return

    print(f"Your token: {token}")


if __name__ == "__main__":
    asyncio.run(main())
```
