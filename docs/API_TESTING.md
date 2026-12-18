# Тестирование HTTP-эндпоинтов в Postman

Приложение серверное (Django Templates), REST API и токенов нет. Аутентификация — сессионная: `sessionid` и `csrftoken` в cookie, защита CSRF. Поэтому «связывание запросов» выполнено через них: после `GET /login/` токен `csrftoken` сохраняется в переменную коллекции, затем подставляется в тело формы (`csrfmiddlewaretoken`) и заголовок `X-CSRFToken` последующих запросов. Cookie `sessionid` Postman хранит сам.

Файлы: `postman/collection.json` (41 запрос, 7 папок), `postman/environment.json`.

## Подготовка

1. Запустить приложение (`python manage.py runserver`).
2. Создать пользователей `client1` (с профилем `Client`), `admin` и мастера; в `environment.json` указать пароли и `service_id`, `master_id`, `service_type_id`. `foreign_item_id` — id позиции корзины другой сессии (для проверки IDOR), по умолчанию несуществующий.
3. Импортировать коллекцию и окружение в Postman.

## Запуск с отчётом

Postman: Runner → выбрать коллекцию и окружение → Run, порядок запросов не менять.

Командная строка:

```bash
npm install -g newman newman-reporter-htmlextra
newman run postman/collection.json -e postman/environment.json -r cli,htmlextra --reporter-htmlextra-export postman/report.html
```

## Состав коллекции

| Папка | Эндпоинты | Позитивные | Негативные |
|---|---|---|---|
| 01 Аутентификация | `GET/POST /login/` | Вход: 302, cookie `sessionid` | Неверный пароль: 200, редиректа нет |
| 02 Каталог | `/services/`, `?q=`, `/services/<id>/` | 200, `text/html`, время ответа | Несуществующая услуга и ручка: 404; нечисловой фильтр (дефект D-06) |
| 03 Корзина | `/cart/add/<id>/`, `/cart/`, `/checkout/` | 302 на `/cart/`, 200, оформление | Несуществующая услуга: 404; без CSRF: 403; пустая корзина |
| 04 Заказы и кабинет | `/orders/add/`, `/orders/`, `/dashboard/client/`, `/reviews/` | Заказ: 302 на `/orders/`; отзыв | Без услуг: форма с ошибкой; оценка 0 |
| 05 Права клиента | `/dashboard/master/`, `/stats/`, `/services/add/`, `/parts/` | — | Редирект на вход; IDOR по корзине: 404; выход |
| 06 Администратор | `/parts/`, `/stats/`, `/services/add/` | 200; создание услуги: 302 | Цена 0: форма с ошибкой |
| 07 Аноним и безопасность | `/orders/`, `/dashboard/client/`, `/stats/` | — | Редирект; 404 и ошибка без трассировки/SQL |

Структура ответа HTML проверяется через заголовок `Content-Type` и фрагменты тела; значения полей — через редирект `Location` и сообщения формы.

## Ожидаемые падения (дефекты)

| Запрос | Причина | Дефект |
|---|---|---|
| 02: фильтр цены с нечисловым значением | 500 вместо 200 | D-06 |
| 07: ошибка не раскрывает стек | При `DEBUG=True` видна трассировка | D-10 |

Если эти запросы проходят, дефект исправлен или запуск идёт с `DATABASE_URL`.
