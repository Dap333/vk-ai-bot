# 05. Клавиатуры, вложения, шаблоны, форматирование, uploaders

Источники:
- <https://vkbottle.readthedocs.io/ru/latest/tutorial/keyboards-attachments/>
- <https://vkbottle.readthedocs.io/ru/latest/tools/keyboard/>
- <https://vkbottle.readthedocs.io/ru/latest/tools/template/>
- <https://vkbottle.readthedocs.io/ru/latest/tools/formatting/>
- <https://vkbottle.readthedocs.io/ru/latest/tools/uploaders/>

## Клавиатуры

### Создание через `Keyboard`

```python
from vkbottle import Keyboard
```

`Keyboard` принимает параметры `one_time` и `inline` (описаны в документации VK: <https://vk.ru/dev/bots_docs_3?f=4.2.%20Структура%20данных>).

Методы `Keyboard`:

- `add(action, color)` — добавляет кнопку к текущему ряду;
- `row()` — создаёт следующий ряд и переводит «курсор» на него;
- `get_json()` — преобразует клавиатуру в JSON-объект для отправки в сообщении.

Создание использует `json.dumps`. Если клавиатура статична, можно создать её один раз и переиспользовать уже преобразованную.

```python
keyboard = ...  # see examples above


@bot.on.message()
async def send_keyboard(message):
    await message.answer("Here is your keyboard!", keyboard=keyboard)
```

Примеры: <https://github.com/vkbottle/vkbottle/tree/master/examples/high-level/generate_keyboard.py>.

### Импорт `Keyboard`, `KeyboardButtonColor`, actions

```python
from vkbottle import Keyboard, KeyboardButtonColor, Text

keyboard = Keyboard(one_time=True, inline=False)
# О параметрах one_time и inline вы можете прочитать в документации к апи вконтакте
keyboard.add(Text("Кнопка 1"), color=KeyboardButtonColor.POSITIVE)
# Первая строка (ряд) добавляется автоматически
keyboard.row()  # Переходим на следующую строку
keyboard.add(Text("Кнопка 2"))
keyboard.add(Text("Кнопка 3", payload={"command": 3}))
```

Отправка:

```python
await message.answer(message="Смотри сколько кнопок!!", keyboard=keyboard.get_json())
```

### Builder-интерфейс

```python
from vkbottle import Keyboard, KeyboardButtonColor, Text

# ...
keyboard = (
    Keyboard(one_time=True, inline=False)
    .add(Text("Кнопка 1"), color=KeyboardButtonColor.POSITIVE)
    .row()
    .add(Text("Кнопка 2"))
    .add(Text("Кнопка 3", payload={"command": 3}))
).get_json()

await message.answer(
    message="Смотри сколько кнопок!!",
    keyboard=keyboard
)
```

Чтобы удалить клавиатуру у пользователя, нужно отправить `EMPTY_KEYBOARD`.

Доступные actions для импорта: `Text`, `OpenLink`, `Location`, `VKApps`, `Callback`.

## Вложения

### Если уже есть ссылка на вложение

Ссылка вида `"type{OWNER_ID}_{ITEM_ID}"` (например, `"photo-41629685_457239401"`):

```python
attachment = ...  # see example above


@bot.on.message
async def send_attachment(message):
    await message.answer("See that attachment!", attachment=attachment)
```

### Если вложения загружаются динамически

Нужны загрузчики (uploaders):

```python
uploader = AnyUploader(bot.api)  # see uploaders types in "Uploaders documentation" above


@bot.on.message()
async def send_attachment(message):
    attachment = await uploader.upload("path/to/file")
    await message.answer("See that attachment!", attachment=attachment)
```

## Uploaders

Типы аплоадеров: `audio` (аудио), `doc` (документы), `photo` (фото), `speech` (аудиофайлы для распознавания речи), `video` (видео).

Пример:

```python
from vkbottle import PhotoMessageUploader
from vkbottle.bot import Bot

bot = Bot("token")
photo_uploader = PhotoMessageUploader(bot.api)

@bot.on.message(text="photo")
async def handler(message):
    photo = await photo_uploader.upload(
        file_source="photo.png",
        peer_id=m.peer_id,
    )
    await message.answer(attachment=photo)

bot.run_forever()
```

Интерфейс:

- аплоадер принимает объект `API` при инициализации;
- методы `.upload(...)` (возвращает готовую строку аттачмента) и `.raw_upload(...)` (возвращает словарь с ответом сервера); интерфейс одинаковый;
- не все аплоадеры имеют `upload` — для некоторых невозможно вернуть строку аттачмента;
- сервер аплоадера получается методом `.get_server(...)`;
- базовые методы: `.upload_files(url, files)` (POST), `.get_bytes_io(data)`, `.generate_attachment_string(attachment_type, owner_id, item_id, access_key)`, `.read(file_source)` (читает файл, если строка; возвращает байты, если байты).

Виды аплоадеров:

- Для фото: `PhotoMessageUploader` (в сообщение), `PhotoToAlbumUploader` (в альбом), `PhotoWallUploader` (на стену), `PhotoFaviconUploader` (аватарка), `PhotoChatFaviconUploader` (аватарка беседы), `PhotoMarketUploader` (картинка товара).
- Для документов: `DocWallUploader` (на стену), `DocMessagesUploader` (в сообщение), `VoiceMessageUploader` (голосовые), `GraffitiUploader` (граффити).
- `AudioUploader`, `VideoUploader`.

Пример: <https://github.com/vkbottle/vkbottle/blob/master/examples/high-level/uploaders_example.py>.

## Шаблоны

VK поддерживает шаблоны (карусель). Документация VK: <https://vk.ru/dev/bot_docs_templates?f=5.%20Шаблоны%20сообщений>.

- `TemplateElement` — элемент шаблона (поля соответствуют полям документации VK);
- `template_gen` — создаёт шаблон из элементов.

```python
from vkbottle.tools import template_gen, TemplateElement

my_template = template_gen(TemplateElement(...), TemplateElement(...), TemplateElement(...))
```

`my_template` — готовый JSON для отправки в сообщении:

```python
my_template = ...  # see example above


@bot.on.message()
async def send_template(message):
    await message.answer("Sending template...", template=my_template)
```

Также из `vkbottle`:

```python
from vkbottle import TemplateElement, template_gen

my_template = template_gen(
    TemplateElement(...), # о том как нужно сочетать параметры можно
    TemplateElement(...)  # прочитать в документации Вконтакте выше
)
# my_template - готовый для отправки json
# ...
await message.answer("Держи карусель!", template=my_template)
```

## Formatting

`Formatter` наследует `str`, перегружает `format` и `format_map`. Импорт:

```python
from vkbottle.tools.formatting import Formatter
```

Типы форматирования: **bold** (полужирный), *italic* (курсив), `url` (ссылка), underline (подчёркнутый). Для типов есть одноимённые функции в `vkbottle.tools.formatting`.

`format` принимает `*args`, `**kwargs` и подставляет в `{}`:

```python
Formatter("Hi, {}.").format("Alex")
# Hi, Alex.
Formatter("Hi, {name}.").format(name="Maria")
# Hi, Maria.
```

Специальные идентификаторы (`bold`, `italic`, `underline`):

```python
Formatter("{:bold}, nice formatting!").format("Wow")
# Wow, nice formatting!
Formatter("{framework:italic} has been around for over 5 years!").format(framework="vkbottle")
# vkbottle has been around for over 5 years!
```

Комбинация форматов через `+`:

```python
Formatter("Very cool {:bold+italic} ^_^").format("bold-italic message")
# Very cool bold-italic message ^_^
```

`format_map` принимает один `Mapping`:

```python
Formatter("My bestie is {bestie:underline}").format_map({"bestie": "telegrinder")
# My bestie is telegrinder
```

Свойства `Formatter` для JSON: `format_data` (словарь `{"version": ..., "items": [...]}`) и `raw_format_data` (сырой объект `format_data`). `format_data` нужен методам, работающим с форматированным текстом (например, `messages.send`).

Класс `Format` представляет типы форматирования; поддерживает `+=`, конкатенацию строк и типов:

```python
from vkbottle.tools.formatting import Format
```

```python
bold("Hello, ") + italic("World!")
# Hello, World! ('Hello, ' is bold, 'World!' is italic)
"Hello, " + italic("World!")
# Hello, World! ('World!' is italic)
bold("Hello") + ", " + italic("World!")
# Hello, World! ('Hello' is bold, 'World!' is italic)
bold("vkbottle documentation:") + " " + url(italic("click me"), href="vkbottle.readthedocs.io/ru/latest")
# vkbottle documentation: click me ('click me' has an url)
```

Методы `Format` для JSON: `as_data` и `as_raw_data`. Использование с `message.answer()`:

```python
await message.answer(Formatter("Hello, {:bold}!").format("World"))
await message.answer(underline(bold("Hello") + ", " + italic("World!")))
```
