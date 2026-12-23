# Документация vkbottle (конспект по официальному сайту)

Источник: <https://vkbottle.readthedocs.io/ru/latest/> (sitemap, `lastmod` 2026-04-02; просканировано 2026-12-23, 56 страниц).
Все примеры кода ниже скопированы с сайта без изменений. Формулировки — конспект по страницам сайта.

## Что такое vkbottle

VKBottle — фреймворк для работы с VK API. Основные слои:

- **high-level**: `Bot` (сообщества, LongPoll), `User` (юзерботы), labeler'ы, правила, мидлвари, view, state dispenser;
- **low-level**: `API`, HTTP-клиент, Polling (`BotPolling` / `UserPolling`), Callback API, валидаторы, генераторы токенов, обработка исключений;
- **tools**: клавиатуры, форматтеры, загрузчики, шаблоны, `LoopWrapper`, `WaiterMachine`, `UserAuth`, `CtxStorage`, `vkscript`, `MessageEvent`.

Официальные разделы сайта: [туториал](https://vkbottle.readthedocs.io/ru/latest/tutorial/), [FAQ](https://vkbottle.readthedocs.io/ru/latest/tutorial/faq/), [high-level](https://vkbottle.readthedocs.io/ru/latest/high-level/), [low-level](https://vkbottle.readthedocs.io/ru/latest/low-level/), [tools](https://vkbottle.readthedocs.io/ru/latest/tools/), [кастомизация зависимостей](https://vkbottle.readthedocs.io/ru/latest/modules/).

## Файлы конспекта

| Файл | Содержание |
| --- | --- |
| [01-quickstart.md](01-quickstart.md) | `API`, первый запрос, `Bot`, первые хендлеры, запуск |
| [02-rules.md](02-rules.md) | Правила (rules), свои `ABCRule`, шорткаты, все встроенные правила |
| [03-code-separation.md](03-code-separation.md) | Структура проекта, `BotLabeler`, разделение кода, мультибот, `User` |
| [04-handling.md](04-handling.md) | Хендлеры, view, роутер, мидлвари, return manager, state dispenser, ошибки |
| [05-keyboards-attachments-formatting.md](05-keyboards-attachments-formatting.md) | Клавиатуры, вложения, шаблоны, форматирование текста, uploaders |
| [06-tools.md](06-tools.md) | `LoopWrapper`, `WaiterMachine`, `CtxStorage`, `MessageEvent`, `vkscript`, `UserAuth` |
| [07-longpoll.md](07-longpoll.md) | **LongPoll API**: поллинг, параметры, запуск, мультибот, ограничения |
| [08-low-level.md](08-low-level.md) | Низкоуровневые API, HTTP-клиент, валидаторы, rescheduler, токены, Callback API, исключения, зависимости |
| [09-faq-changelog.md](09-faq-changelog.md) | Asyncio FAQ, частые вопросы, изменения версий 4.0–4.3 |

## Ключевые выводы

- Всё асинхронное: методы API вызываются через `await`, хендлеры объявляются `async def`.
- `Bot` — только для сообществ (токен сообщества). Для юзербота — `User` из `vkbottle.user` (использование ограничено правилами VK, см. [03-code-separation.md](03-code-separation.md)).
- Точка входа в обработку — labeler: `@bot.on.message(...)`, `@bot.on.private_message(...)`, `@bot.on.chat_message(...)`.
- Запуск LongPoll: `bot.run_forever()` (синхронно) или `await bot.run_polling()` (в async-коде).
- Лейблеры можно разносить по файлам и загружать через `labeler.load(...)` / `bot.labeler.load(...)`.
- Примеры кода на сайте иногда неполные/учебные (например, `TemplateElement(...)`, `AnyUploader`); они оставлены как на сайте.
