# 02. Правила (rules)

Источники:
- <https://vkbottle.readthedocs.io/ru/latest/tutorial/rules/>
- <https://vkbottle.readthedocs.io/ru/latest/high-level/handling/rules/>
- <https://vkbottle.readthedocs.io/ru/latest/high-level/builtin-rules/>

Правила нужны, чтобы хендлер ловил только нужные сообщения/иветы. Встроенные рулзы работают только с объектами `Message` (и `MessageEvent` из `vkbottle.bot`); для сырых ивентов нужна своя реализация.

## Способы использования

### 1. Импорт из `vkbottle.dispatch.rules.base`

```python
from vkbottle.dispatch.rules.base import CommandRule

@bot.on.message(CommandRule("say", ["!", "/"], 1))
async def say_handler(message: Message, args: tuple[str]):
    await message.answer(f"<<{args[0]}>>")
```

### 2. Шорткаты (shortcuts)

```python
@bot.on.message(command=("say", 1))
async def say_handler(message: Message, args: tuple[str]):
    await message.answer(f"<<{args[0]}>>")
```

Некоторые правила принимают итерируемый объект; при использовании шортката аргументы можно передавать кортежем:

```python
@bot.on.message(command=("help", 0))
```

## Список шорткатов (labeler custom rules)

| Шорткат | От какого правила |
| --- | --- |
| `from_chat` | `PeerRule` |
| `mention` | `MentionRule` |
| `command` | `CommandRule` |
| `from_user` | `FromUserRule` |
| `peer_ids` | `FromPeerRule` |
| `sticker` | `StickerRule` |
| `attachment` | `AttachmentTypeRule` |
| `levenshtein`, `lev` | `LevenshteinRule` |
| `length` | `MessageLengthRule` |
| `action` | `ChatActionRule` |
| `payload` | `PayloadRule` |
| `payload_contains` | `PayloadContainsRule` |
| `payload_map` | `PayloadMapRule` |
| `func` | `FuncRule` |
| `coroutine`, `coro` | `CoroutineRule` |
| `state` | `StateRule` |
| `state_group` | `StateGroupRule` |
| `regexp`, `regex` | `RegexRule` |
| `macro` | `MacroRule` |
| `text` | `VBMLRule` |
| `fuzzy` | `FuzzyTextRule` |

Логика рулзов на GitHub: <https://github.com/vkbottle/vkbottle/blob/master/vkbottle/dispatch/rules/base.py>.

## Создание собственных правил напрямую

Правило — класс, соответствующий интерфейсу `ABCRule`, реализующий асинхронный `check(event)`. Возвращает `False` (не прошло), `True` или словарь с аргументами, которые распакуются в хендлер как непозиционные аргументы.

```python
from typing import Union

from vkbottle.bot import Message
from vkbottle.dispatch.rules import ABCRule

class MyRule(ABCRule[Message]):
    async def check(self, event: Message) -> dict[str, Any] | bool:
        ...
```

Логика: проверять, что длина сообщения меньше 100 символов:

```python
return len(message.text) < 100
```

Итог (без `Union`):

```python
from typing import Union

from vkbottle.bot import Message
from vkbottle.dispatch.rules import ABCRule

class MyRule(ABCRule[Message]):
    async def check(self, event: Message) -> bool:
        return len(event.text) < 100
```

Использование:

```python
@bot.on.message(MyRule())
```

Чтобы использовать шорткат, нужны параметры правила — добавляются через `__init__`:

```python
# Новый вид правила
class MyRule(ABCRule[Message]):
    def __init__(self, lt: int = 100):
        self.lt = lt

    async def check(self, event: Message) -> bool:
        return len(event.text) < self.lt
```

Зарегистрировать правило в лейблере (до объявления хендлеров):

```python
bot.labeler.custom_rules["my_rule"] = MyRule
```

Использование шортката:

```python
@bot.on.message(my_rule=50)
```

## Правила-врапперы

Врапперы — правила, которые исполняют код, полученный как параметры.

- `func` — шорткат для `FuncRule` (принимает функцию, в т.ч. лямбду);
- `coro` / `coroutine` — шорткат для `CoroutineRule`.

`FuncRule` принимает функцию:

```python
@bot.on.message(func=lambda message: len(message.text) < 100)
```

## Встроенные правила (подробно)

### PeerRule

`PeerRule(from_chat: bool = True)` — ограничение источника сообщения. `PeerRule(from_chat=False)` — только личный диалог с ботом.

### MentionRule

`MentionRule(mention_only: bool = False)` — проверка, что бот упомянут в сообщении. `mention_only` — кроме упоминания в сообщении ничего не должно быть; иначе упоминание удаляется из сообщения, чтобы другие правила обработали сам текст.

С версии 4.1: у `Message` есть атрибут `mention` (объект `Mention` с полями `id` и `text`). Если сообщение начинается с упоминания и у `message_view` установлен `replace_mention = True`, упоминание удаляется автоматически, данные пишутся в `Message.mention`. Для использования `MentionRule` этот флаг должен быть включён:

```python
bot.labeler.message_view.replace_mention = True

@bot.on.message(mention=True)
async def mention_handler(message: Message):
    await message.answer(f'Привет!')
```

### CommandRule

```python
CommandRule(
    command_text,
    prefixes,
    args_count = 0,
    sep = " "
)
```

Команда выглядит так:

```python
{prefix}{command_text}{sep.join(args)}
```

`command_text` — можно передать несколько вариантов названия команды; `prefixes` — несколько префиксов (`'/'`, `'!'`); `args_count` — количество обязательных аргументов с разделителем `sep`.

### VBMLRule

```python
VBMLRule(
    pattern,
    patcher = None,
    flags = None
)
```

Парсер текстов сообщений (разметка VBML). Пример:

```python
rule = VBMLRule("/cmd <eggs:int>")
rst = await rule.check(Message(text="/cmd 11", ...))
assert rst == {"eggs": 11}
```

Документация VBML: <https://github.com/tesseradecade/vbml/blob/master/docs/index.md>.

### RegexRule

`RegexRule(regexp)` — проверка текста сообщения на регулярное выражение.

### StickerRule

`StickerRule(sticker_ids = None)` — отлов стикеров. Если `sticker_ids = None`, проходит любое сообщение, содержащее стикер.

### FromPeerRule

`FromPeerRule(peer_ids)` — отлов сообщений от пользователя/группы с одним из указанных ID.

### AttachementTypeRule

`AttachementTypeRule(attachment_types)` — отлов сообщений с указанным типом вложений (например, `photo`).

### ForwardMessagesRule

Проверяет, что сообщение содержит вложенные сообщения.

### ReplyMessageRule

`ReplyMessageRule(reply_message: bool = True)`.

### GeoRule

Отлов сообщений с геометкой.

### LevenshteinRule

`LevenshteinRule(levenshtein_texts, max_distance: int = 1)` — fuzzy string matching; `max_distance` — максимальное отклонение. Помечено как устаревающее (Deprecation), рекомендуется `FuzzyTextRule`.

### FuzzyTextRule

`FuzzyTextRule(texts, min_ratio: float = 0.7)` — fuzzy string matching; `min_ratio` — минимальная похожесть (0..1).

### MessageLengthRule

`MessageLengthRule(min_length: int)` — ограничение минимальной длины текстового сообщения.

### ChatActionRule

`ChatActionRule(chat_action_types)` — отлов событий в беседах (например, `chat_invite_user`). Документация VK: <https://dev.vk.ru/reference/objects/message#action>.

### PayloadRule

`PayloadRule(payload)` — payload сообщения равен одному из данных.

### PayloadContainsRule

`PayloadContainsRule(payload_part)` — payload содержит данную часть.

### PayloadMapRule

`PayloadMapRule(payload_map)` — ассоциации значений и типов в payload.

Такой payload:

```python
{"name": "boba", "data": {"action": "do", "number": 12}}
```

выражается маппингом:

```python
PayloadMapRule({"name": str, "data": {"action": str, "number": int}})
```

Вместо типов можно передавать валидатор (`ABCValidator`), функцию (вызывается со значением из payload) или literal-значение:

```python
PayloadMapRule(
    {
        "name": "boba",
        "data": {
            "action": lambda x: x in ("do", "undo"),
            "number": int,
        }
    }
)
```

### FromUserRule

`FromUserRule(from_user: bool = True)` — сообщение отправлено пользователем, а не ботом. При `False` — наоборот.

### FuncRule

`FuncRule(func)` — функция вызывается с единственным аргументом-событием и должна вернуть `bool` или `dict` с обновлением контекста.

### CoroutineRule

`CoroutineRule(coro)` — результат проверки берётся из переданной корутины.

### StateRule

`StateRule(state)` — проверяет, что источник ивента в переданном состоянии. Если `state = None` — проверяет, что источник не находится ни в каком состоянии.

### StateGroupRule

`StateGroupRule(state_group)` — пользователь находится в нужной коллекции состояний.

Экзамплы сайта:
- [labeler-setup](https://github.com/vkbottle/vkbottle/tree/master/examples/high-level/labeler_setup.py)
- [rules-shortcuts](https://github.com/vkbottle/vkbottle/tree/master/examples/high-level/rules_shortcuts.py)
