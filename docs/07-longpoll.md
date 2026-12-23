# 07. LongPoll API (проверенная документация)

## Где на сайте документация по LongPoll

Проверено по полному sitemap сайта (56 страниц). Специальная страница про LongPoll — **одна**:

- <https://vkbottle.readthedocs.io/ru/latest/low-level/polling/> — **Polling** (раздел low-level).

Связанные места, где LongPoll упоминается и используется:

- <https://vkbottle.readthedocs.io/ru/latest/high-level/bot/> — атрибут `bot.polling`, функции `bot.run_polling()` и `bot.run_forever()`;
- <https://vkbottle.readthedocs.io/ru/latest/tutorial/first-bot/> — запуск бота, `run_forever` / `await run_polling()`, настройки лонгпола и версия `5.131`;
- <https://vkbottle.readthedocs.io/ru/latest/high-level/bot/multibot/> — `run_multibot(...)` и `polling_type=BotPolling`;
- <https://vkbottle.readthedocs.io/ru/latest/high-level/user/> — отличия `User Long Poll API` от `Bot Long Poll API`;
- <https://vkbottle.readthedocs.io/ru/latest/low-level/callback/> — альтернатива LongPoll (Callback API), упоминает `construct` у поллинга.

Именно на странице `low-level/polling/` перечислены методы и параметры `BotPolling` / `UserPolling`; отдельных примеров создания `BotPolling(...)` вручную на сайте нет — в high-level сценарии поллинг создаёт и запускает `Bot`.

## Что такое Polling в vkbottle

Цитата со страницы:

> Библиотека использует `Polling`и чтобы реализовывать longpoll. Для ботов и юзеров создан соответствующий поллинг (так как они разные). Вы можете написать свой поллинг базируясь на абстрактном `ABCPolling`

То есть есть отдельные реализации для ботов (`BotPolling`) и для юзеров (`UserPolling`); для кастома — наследование от `ABCPolling`.

## Методы поллинга

### `get_server`

Получает сервер для поллинга и возвращает его.

### `get_event`

Получает сервер из `get_server` в параметр и делает долгий POST-реквест.

### `listen`

Асинхронный итератор (будет использован с `async with`). Генерирует приходящие ивенты.

### `construct`

Принимает API, нужно для того чтобы конструировать поллинг с обновлённым API при каждом вызове. Возвращает собственный инстанс, может быть использован в builder-интерфейсе.

## Стандартные параметры для `BotPolling` / `UserPolling`

- **api** — если не указано, будет получено в `listen`;
- **group_id** / **user_id** — если не указано, будет получено в `listen`;
- **wait** — лимит секунд, после которого VK будет принудительно возвращать ответ на долгий реквест (даже если нет обновлений);
- **rps_delay** — если не указано, задержка равна 0.

## Создание кастомного поллинга

Кастомный поллинг должен унаследовать `ABCPolling` и имплементировать вышеупомянутые методы (`get_server`, `get_event`, `listen`, `construct`).

## Запуск LongPoll у бота (high-level)

Атрибуты `Bot` (страница `high-level/bot/`):

- `bot.polling` — инстанс поллинга (ссылка на документацию Polling);
- `bot.api` — API;
- `bot.router`, `bot.labeler`/`bot.on`, `bot.callback`, `bot.error_handler`, `bot.loop_wrapper`.

Функции:

### `bot.run_polling()`

Асинхронный запуск longpoll.

### `bot.run_forever()`

Синхронный запуск longpoll. Добавляет `run_polling` в таски `bot.loop_wrapper` и вызывает `bot.loop_wrapper.run()`.

Пример из туториала:

```python
from vkbottle.bot import Bot, Message

bot = Bot(token="token")

@bot.on.message(text="Привет")
async def hi_handler(message: Message):
    users_info = await bot.api.users.get(message.from_id)
    await message.answer("Привет, {}".format(users_info[0].first_name))

bot.run_forever()
```

Пояснение из туториала: `bot.run_forever()` помогает асинхронно запустить бота из синхронной среды; если среда уже асинхронная — можно использовать `await run_polling()`.

Важно из туториала (частная причина, почему LongPoll не работает):

> Если представленный код не работает, проверьте поставили ли вы галочки в настройках лонгпола на нужные события (в данном случае на новые сообщения) и сам лонгпол (стабильна версия `5.131`)

То есть в настройках сообщества должны быть включены нужные события LongPoll, а версия API — `5.131`.

## Несколько LongPoll'ов: Multibot

Мультибот запускает несколько лонгполов на переданных API и обрабатывает ивенты со всех лонгполов одним основным ботом.

```python
run_multibot(bot, apis, polling_type=BotPolling)
```

Импортируется из `vkbottle.bot`. Добавляет `run_polling` в таски и запускает event loop.

- Основному боту передавать токен для создания API не нужно.
- `apis` — любой итерируемый объект.
- `polling_type` — можно заменить, если кастомизируете поллинг.

Пример: <https://github.com/vkbottle/vkbottle/tree/master/examples/high-level/multibot.py>.

## LongPoll и User (юзербот)

`User Long Poll API` и `Bot Long Poll API` сильно различаются. Из-за этого универсальные типы фреймворка не поддерживают специфичные функции, а в `Rule` и `Middleware` нужны дженерики. Использование юзербота ограничено правилами VK (п. 6.3.9, 6.7); подробнее — в [03-code-separation.md](03-code-separation.md).

## LongPoll или Callback API

- **LongPoll** — `Bot` сам ходит на сервер VK (`bot.run_forever()` / `await bot.run_polling()`), нужны только токен и включённые события в настройках сообщества.
- **Callback API** — VK сам присылает события на ваш HTTP-сервер: нужен собственный сервер с доменным именем (DDNS не работает), настраивается через `BotCallback` и `Bot(token=TOKEN, callback=callback)`, события обрабатываются через `await bot.process_event(event)`. Подробнее — в [08-low-level.md](08-low-level.md) и туториале `tutorial/callback-bot/`.
