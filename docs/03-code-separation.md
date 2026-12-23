# 03. Разделение кода, лейблеры, мультибот, User

Источники:
- <https://vkbottle.readthedocs.io/ru/latest/tutorial/code-separation/>
- <https://vkbottle.readthedocs.io/ru/latest/high-level/bot/labeler/>
- <https://vkbottle.readthedocs.io/ru/latest/high-level/bot/blueprint/>
- <https://vkbottle.readthedocs.io/ru/latest/high-level/bot/multibot/>
- <https://vkbottle.readthedocs.io/ru/latest/high-level/user/>

## Разделение кода

Составляющие фреймворка можно использовать отдельно от `Bot`. Правила в `auto_rules` накладываются на все хендлеры сообщений (для сырых ивентов — `raw_event_auto_rules` и кастомные правила).

### Стандартная иерархия файлов

```
/src/
├── handlers
│   ├── __init__.py
│   ├── admin.py
│   ├── chat.py
│   └── ping.py
├── bot.py
└── config.py
```

### `config.py`

Глобальные переменные проекта:

```python
from vkbottle import API, BuiltinStateDispenser
from vkbottle.bot import BotLabeler

api = API("token")
labeler = BotLabeler()
state_dispenser = BuiltinStateDispenser()
```

Примечание сайта: стейт диспенсер в примере объявлен для наглядности; если используете — импортируйте из `config.py` и не забудьте указать `state_dispenser` в `Bot` в `bot.py`.

### `ping.py`

```python
from config import labeler

@labeler.message(text="ping")
async def ping_handler(message):
    await message.answer("pong")
```

### `chat.py`

Используется `auto_rules`, чтобы автоматически добавлять правила к хендлерам. Создаётся отдельный лейблер для этого файла:

1. В `auto_rules` добавляется правило, что все сообщения идут только из чата.
2. Создаётся правило, получающее информацию о чате и возвращающее её для всех хендлеров этого лейблера.
3. Добавляются хендлеры.

```python
from vkbottle.bot import BotLabeler, Message, rules
from vkbottle_types.objects import MessagesConversation

class ChatInfoRule(rules.ABCRule[Message]):
    async def check(self, message: Message) -> dict[str, Any]:
        chats_info = await message.ctx_api.messages.get_conversations_by_id(message.peer_id)
        return {"chat": chats_info.items[0]}

chat_labeler = BotLabeler()
chat_labeler.vbml_ignore_case = True
chat_labeler.auto_rules = [rules.PeerRule(from_chat=True), ChatInfoRule()]

@chat_labeler.message(command="самобан")
async def kick(message: Message, chat: MessagesConversation):
    await message.ctx_api.messages.remove_chat_user(message.chat_id, message.from_id)
    await message.answer(f"Участник самоустранился из {chat.chat_settings.title} по собственному желанию")

@chat_labeler.message(text="где я")
async def where_am_i(message: Message, chat: MessagesConversation):
    await message.answer(f"Вы в <<{chat.chat_settings.title}>>")
```

### `admin.py`

Команды только для создателя бота:

1. Проверка на id пользователя, написавшего сообщение.
2. Несколько хендлеров.

```python
from vkbottle.bot import BotLabeler, Message, rules

admin_labeler = BotLabeler()
admin_labeler.auto_rules = [rules.FromPeerRule(1)]  # Допустим, вы являетесь Павлом Дуровым

@admin_labeler.message(command="halt")
async def halt(_):
    exit(0)
```

### `handlers/__init__.py`

```python
from .chat import chat_labeler
from .admin import admin_labeler
from .ping import labeler
# Если использовать глобальный лейблер, то все хендлеры будут зарегистрированы в том же порядке, в котором они были импортированы
__all__ = ("admin_labeler", "chat_labeler", "labeler")
```

### `bot.py`

```python
from vkbottle import Bot
from config import api, state_dispenser, labeler
from handlers import chat_labeler, admin_labeler
```

Загрузка хендлеров в глобальный лейблер:

```python
labeler.load(chat_labeler)
labeler.load(admin_labeler)
```

Создание бота:

```python
bot = Bot(
    api=api,
    labeler=labeler,
    state_dispenser=state_dispenser,
)
```

Запуск:

```python
bot.run_forever()
```

Экзампл сайта: [code_separation](https://github.com/vkbottle/vkbottle/tree/master/examples/high-level/code_separation).

## Bot-Labeler

Удобная оболочка над роутерами; с помощью лейблера создаются хендлеры. Может использоваться как портабельный диспатчер. Метод `load` загружает хендлеры и мидлвари из переданного лейблера в текущий.

`bot.py`:

```python
from vkbottle import Bot
from routes import labelers

bot = Bot("token")

for custom_labeler in labelers:
    bot.labeler.load(custom_labeler)

bot.run_forever()
```

`routes/__init__.py`:

```python
from . import greetings, goodbyes

labelers = [greetings.bl, goodbyes.bl]
```

`routes/greetings.py`:

```python
from vkbottle.bot import BotLabeler, Message

bl = BotLabeler()

@bl.message(text=["привет", "хай", "здравствуй"])
async def greeting(message: Message):
    await message.answer("Привет, друг")
```

`routes/goodbyes.py`:

```python
from vkbottle.bot import BotLabeler, Message

bl = BotLabeler()

@bl.message(text=["пока", "до свидания"])
async def greeting(message: Message):
    await message.answer("До новых встреч")
```

## Blueprint

`Blueprint` — устаревшая часть фреймворка, будет удалена в следующих версиях. Вместо неё — разделение кода через лейблеры (см. выше).

## Multibot

Мультибот запускает несколько лонгполов на переданных API и обрабатывает ивенты со всех лонгполов одним основным ботом. `run_multibot` импортируется из `vkbottle.bot`; добавляет `run_polling` в таски и запускает event loop.

```python
run_multibot(bot, apis, polling_type=BotPolling)
```

- Основному боту токен для создания API передавать не нужно.
- `apis` — любой итерируемый объект.
- `polling_type` — можно изменить, если кастомизируете поллинг.

Пример: <https://github.com/vkbottle/vkbottle/tree/master/examples/high-level/multibot.py>.

## User (юзербот)

`User` реализован «для галочки». Его использование запрещено правилами ВКонтакте (п. 6.3.9 и 6.7, цитаты — на странице high-level/user/). Фреймворк не несёт ответственности за аккаунты.

Разница `User Long Poll API` и `Bot Long Poll API` накладывает ограничения на фреймворк: универсальные типы не поддерживают специфичные функции, нужны дженерики в `Rule` и `Middleware`.

Импорт из `vkbottle.user`: `User`, `Blueprint`, `UserLabeler`, `Message`, `run_multibot`, `views`. Всё остальное идентично обычным ботам.
