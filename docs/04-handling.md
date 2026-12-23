# 04. Обработка событий: хендлеры, view, мидлвари, стейты, ошибки

Источники:
- <https://vkbottle.readthedocs.io/ru/latest/high-level/handling/handler/>
- <https://vkbottle.readthedocs.io/ru/latest/high-level/handling/view/>
- <https://vkbottle.readthedocs.io/ru/latest/high-level/handling/router/>
- <https://vkbottle.readthedocs.io/ru/latest/high-level/handling/middleware/>
- <https://vkbottle.readthedocs.io/ru/latest/high-level/handling/return-manager/>
- <https://vkbottle.readthedocs.io/ru/latest/high-level/handling/state-dispenser/>
- <https://vkbottle.readthedocs.io/ru/latest/tutorial/middlewares-return-managers/>
- <https://vkbottle.readthedocs.io/ru/latest/tutorial/error-handling/>
- <https://vkbottle.readthedocs.io/ru/latest/low-level/exception_handling/error-handler/>
- <https://vkbottle.readthedocs.io/ru/latest/low-level/exception_handling/code-exception/>

## Хендлеры

Хендлер — конечная точка обработки событий. Бывают **блокирующими** (если нашёлся подходящий хендлер, остальные не проверяются и не выполняются) и **неблокирующими**. По умолчанию все хендлеры блокирующие.

```python
from vkbottle.bot import Bot, Message

bot = Bot("token")

@bot.on.message()
async def any_message(message: Message):
    await message.answer("Привет я бот")

bot.run_forever()
```

Типы хендлеров сообщений:

- `message` — все сообщения (чат и личка);
- `chat_message` — только сообщения из чатов;
- `private_message` — только из личных диалогов.

Они оперируют предустановленным `PeerRule`:

- `message` — не предустанавливается;
- `chat_message` — `PeerRule(True)`;
- `private_message` — `PeerRule(False)`.

Декоратор принимает инстансы правил (`ABCRule`) и `kwargs` из `custom_rules`.

Если правило вернуло словарь, он распаковывается и передаётся аргументами в хендлер (если хендлер их принимает):

```python
# Кастомное правило MyRule возвращает словарь `{"some_key": "some_value"}`
@bot.on.message(MyRule())
async def some_key_handler(message: Message, some_key: str):
    await message.answer(f"some_key={some_value}")

@bot.on.message(MyRule())
async def regular_handler(message: Message):
    await message.answer("Этот хендлер не принимает аргумент 'some_key', поэтому он и не был передан")

@bot.on.message(MyRule())
async def kwargs_handler(message: Message, **kwargs: Any):
    await message.answer(f"В хендлере переданы аргументы: {kwargs}")
    # В хендлере переданы аргументы: {"some_key": "some_value"}
```

## Мидлвари

Мидлвари — внешние слои вокруг обработки хендлеров. Два состояния:

- `pre` — до поиска хендлера (когда только нашёлся нужный view);
- `post` — после обработки хендлера (известно, какие хендлеры сработали и что вернули).

Абстрактный класс — `BaseMiddleware`. Тип ивента указывается в дженерике:

```python
from vkbottle import BaseMiddleware
from vkbottle.bot import Message

class MyMiddleware(BaseMiddleware[Message]):
    ...
```

`pre` имеет доступ к ивенту через `self`, может вернуть ошибку через `self.stop` или обновить контекст через `self.send`:

```python
from vkbottle.bot import Message
from vkbottle import BaseMiddleware, MiddlewareResponse

class NoBotMiddleware(BaseMiddleware[Message]):
    async def pre(self):
        if self.event.from_id < 0:
            self.stop("from_id меньше 0")
```

`post` не может повлиять на обработку ивента; используется для статистики/логов:

```python
from vkbottle.bot import Message
from vkbottle import BaseMiddleware

class LogMiddleware(BaseMiddleware[Message]):
    async def post(self):
        if not self.handlers:
            return

        print(f"{len(self.handlers)} хендлеров сработало на сообщение. "
              f"Они вернули {self.handle_responses}, "
              f"все они принадлежали к view {self.view}")
```

`pre` и `post` можно использовать в одном мидлваре.

### Регистрация мидлварей

Мидлварь принадлежит view; у `MessageView` — `bot.labeler.message_view`, у view есть метод `register_middleware` (можно использовать как декоратор):

```python
bot.labeler.message_view.register_middleware(NoBotMiddleware)
bot.labeler.message_view.register_middleware(LogMiddleware)
```

Полный пример: <https://github.com/vkbottle/vkbottle/tree/master/examples/high-level/middleware_example.py>.

### Атрибуты `BaseMiddleware`

- `event` — сам ивент;
- `view: ABCView` — view, обрабатывающий ивент;
- `handle_responses: list` — всё, что вернули хендлеры, по порядку;
- `handlers: list[ABCHandler]` — исполненные хендлеры.

`pre`/`post` не принимают аргументов и должны возвращать `None`. `self.stop(ошибка)` срочно останавливает view; `self.send({ключ: значение})` добавляет аргументы в контекст (ключ — имя аргумента). Для `message_view` тип ивента — `Message`, для `raw_event_view` — словарь.

## Return Manager

Для каждого view можно установить `handler_return_manager`, обрабатывающий возвращаемые из хендлеров значения. Для сообщений по умолчанию:

| Тип значения | Что произойдёт |
| --- | --- |
| `str` | строка отправится как сообщение |
| `tuple` или `list` | все элементы конвертируются в строки и отправятся как сообщения |
| `dict` | словарь распакуется как непозиционные аргументы для `message.answer` |

Реализация:

```python
from vkbottle import BaseReturnManager
from vkbottle.bot import Message
from typing import Union

class BotMessageReturnHandler(BaseReturnManager):
    @BaseReturnManager.instance_of(str)
    async def str_handler(self, value: str, message: Message, _: dict[str, Any]):
        await message.answer(value)

    @BaseReturnManager.instance_of((tuple, list))
    async def iter_handler(self, value: tuple | list, message: Message, _: dict[str, Any]):
        [await message.answer(str(e)) for e in value]

    @BaseReturnManager.instance_of(dict)
    async def dict_handler(self, value: dict, message: Message, _: dict[str, Any]):
        await message.answer(**value)
```

В хендлер приходит: 1) значение из хендлера; 2) объект ивента; 3) данные из рулзов и мидлварей. Декоратор `instance_of` принимает тип или кортеж типов.

## State Dispenser

Стейты нужны для веточной системы организации пользователя (меню, квизы, игры).

Методы:

- `get(peer_id)` → `StatePeer` или `None`;
- `set(peer_id, state, **payload)` → создаёт запись;
- `delete(peer_id)` → удаляет запись.

Получить стейт: `event.state_peer.state`. Ловить по стейту — `StateRule` / `state=`.

```python
from vkbottle import BaseStateGroup
from vkbottle.bot import Message, Bot

bot = Bot("t")

class SuperStates(BaseStateGroup):
    AWKWARD_STATE = "awkward"
    CONFIDENT_STATE = "confident"
    TERRIFYING_STATE = "terrifying"

@bot.on.message(state=SuperStates.AWKWARD_STATE)  # StateRule(SuperStates.AWKWARD_STATE)
async def awkward_handler(message: Message):
    await message.answer("oi awkward")

@bot.on.message(lev="/die")
async def die_handler(message: Message):
    await bot.state_dispenser.set(message.peer_id, SuperStates.AWKWARD_STATE)
    return "ok"

bot.run_forever()
```

`.set()` может принимать `**payload`, позже доступный как словарь `message.state_peer.payload`:

```python
# ... In handler:
await bot.state_dispenser.set(message.peer_id, SuperStates.TERRIFYING_STATE, something=1)
# ... With state:
print(message.state_peer.payload["something"])  # 1
```

## View

View — «большие хендлеры», блокирующие менеджеры хендлеров. Если `process_event` вернул `True`, другие view не проверяются. Сначала вызывается `process_view` (должен вернуть bool), затем `handle_event` (подбор хендлера и запуск мидлварей).

Метод `register_middleware(BaseMiddleware)` добавляет мидлварь в `view.middlewares`.

У view минимум 4 атрибута: `handlers` (лист `ABCHandler`), `middlewares` (сет классов `BaseMiddleware`), `middleware_instances`, `handler_return_manager`. Рекомендуются `handlers` и `middlewares`.

Пример кастомного view:

```python
from vkbottle import ABCView, MiddlewareResponse
from vkbottle_types.events.bot_events import PollVoteNew

class VoteView(ABCView):
    def __init__(self):
        super().__init__()

    async def process_event(self, event: dict[str, Any]): -> bool:
        # Эта функция принимает ивент в форме словаря,
        # она должна определить подходит ли ивент под
        # текущий view или нет и вернуть соответствующее
        # boolean-значение
        return event["type"] == "poll_vote_new"

    async def handle_event(
        self, event: dict, ctx_api: "ABCAPI", state_dispenser: "ABCStateDispenser"
    ):
        # Эта функция полностью обрабатывает
        # полученный ивент
        vote = PollVoteNew(**event)

        # Здесь можно обозначить стейт-каст
        # по определенному ключу для объекта
        vote.object.state_peer = await state_dispenser.cast(vote.object.user_id)

        # Здесь можно имплементировать стандартное поведение мидлварей
        # Например, если `pre_middleware` вернул что-либо, то в одном из
        # мидлварей был вызван `self.stop(...)` - обработка сразу останавливается
        mw_instances = await self.pre_middleware(vote)
        if mw_instances is None:
            return logger.info("Обработка остановлена, pre_middleware вернул ошибку")

        # `handlers` и `handle_responses` нужны для post мидлварей
        handlers = []
        handler_responses = []
        context = dict()

        for handler in self.handlers:
            if not await handler.filter(vote, context):
                continue

            handler_responses.append(await handler.handle(vote, **context))
            handlers.append(handler)

            if handler.blocking:
                break

        # Запуск post-мидлварей
        await self.post_middleware(mw_instances, handler_responses, handlers)
```

Регистрация хендлеров через `FromFuncHandler` и `BotLabeler.views`:

```python
from vkbottle.bot import Bot, rules, BotLabeler
from vkbottle.dispatch.handlers import FromFuncHandler
from vkbottle_types.events.bot_events import PollVoteNew

async def vote_up(vote: PollVoteNew):
    print(
        "{} со стейтом {} голосует за {}".format(
            vote.object.user_id, vote.object.state_peer, vote.object.option_id
        )
    )

async def vote_up_admin(vote: PollVoteNew):
    print("Админ проголосовал за {}", vote.object.option_id)

my_view = VoteView()
my_view.handlers = [
    FromFuncHandler(
        vote_up_admin,
        rules.FuncRule(lambda v: v.object.user_id in admin_ids),
    ),
    FromFuncHandler(vote_up),
]

class MyLabeler(BotLabeler):
    def views(self) -> dict[str, "ABCView"]:
        # Из views должны быть возвращены все view которые
        # будут позже обрабатываться роутером
        return {"vote_view": my_view}

bot = Bot()
bot.labeler = MyLabeler()
admin_ids = [1]
```

## Router

Роутер принимает запрос и передаёт его в подходящий view, перехватывает ошибки при выполнении view.

Атрибуты: `views` (словарь view), `state_dispenser`, `error_handler`.

Методы: `route(event, ctx_api)` (передаёт событие в подходящий view), `construct` (устанавливает атрибуты), `add_view(name, view)`, `view(name, view)` (декоратор).

## Обработка ошибок

`VKAPIError` — подтип `CodeException`; ошибка идентифицируется в `except` как без кода (`except VKAPIError`), так и с кодом (`except VKAPIError[code]`). Поля: `code` (int), `error_msg` (str).

```python
from vkbottle import VKAPIError
```

```python
try:
    await api.messages.send(peer_id=1, message="привет!", random_id=0)
except VKAPIError[902] as e:
    print("не могу отправить сообщение из-за настроек приватности")
except VKAPIError as e:
    print("не могу отправить:", e.error_msg)
```

Список ошибок: <https://dev.vk.ru/reference/errors>.

Специфичные ошибки: `CaptchaError` с полями `captcha_sid` (str) и `captcha_img` (str).

### ErrorHandler у бота

Методы:

- `register_error_handler` — декоратор: типы ошибок + async-хендлер; вызывается при ошибке указанного типа или подтипа;
- `register_undefined_error_handler` — декоратор для неизвестной ошибки;
- `handle(error)` — передаёт ошибку соответствующему хендлеру; если хендлера нет — поднимает ошибку;
- `catch` — декоратор, ловит ошибки из декорированной функции и передаёт в `handle`.

```python
from vkbottle import Bot, VKAPIError

bot = Bot("token")

@bot.error_handler.register_error_handler(RuntimeError)
async def runtime_error_handler(e: RuntimeError):
    print("возникла ошибка runtime", e)

@bot.error_handler.register_error_handler(VKAPIError[902])
async def unable_to_write_handler(e: VKAPIError):
    print("человек не разрешил отправлять сообщения", e)
```

Несколько типов ошибок сразу:

```python
from typing import Union

from vkbottle import Bot, VKAPIError

bot = Bot("token")

@bot.error_handler.register_error_handler(TypeError, ValueError)
async def type_or_value_error_handler(e: TypeError | ValueError):
    print("возникла ошибка type или value", e)

@bot.error_handler.register_error_handler(*VKAPIError[6, 9])
async def limit_reached_write_handler(e: VKAPIError):
    print("ой, слишком много запросов", e)
```

Параметр `redirect_arguments: bool` позволяет передавать в хендлер аргументы из задекорированной `catch` функции; в связке с ботом — контекстные аргументы из правил и мидлварей.

### ErrorHandler отдельно (low-level)

```python
from vkbottle import ErrorHandler

error_handler = ErrorHandler(redirect_arguments=False, raise_exceptions=False)
# Если redirect_arguments = True, то все аргументы обернутой функции будут поступать и в хендлер исключения
# Если raise_exceptions = True, то все необработанные исключения будут выброшены (игнорируется, если есть обработчик для ненайденных ошибок)

@error_handler.register_error_handler(RuntimeError)
async def exc_handler_runtime(e: RuntimeError):
    print("Oh no runtime error occurred:", e)

@error_handler.register_error_handler(LookupError)
async def exc_handler_lookup(e: LookupError):
    print("Oh no lookup error occurred:", e)
```

Хендлер для ненайденных ошибок:

```python
@error_handler.register_undefined_error_handler
async def exc_handler_undefined(e: Exception):
    print("Oh no unknown error occurred", e)
```

Использование:

```python
@error_handler.catch
async def main():
    raise LookupError("I ve lost my keys")
```

```python
import asyncio

asyncio.run(main())
```

Вывод:

```text
Oh no lookup error occurred: I've lost my keys
```
