# Автосервис «Профи»

Веб-приложение для автосервиса: каталог услуг и запчастей, онлайн-заказ услуг у выбранного мастера, личные кабинеты клиента и мастера, корзина, отзывы, информационные разделы и статистика для администратора.

## Назначение и пользователи

**Проблема.** Автосервис принимает заказы и ведёт учёт услуг, запчастей и мастеров вручную, у клиентов нет единой точки информации.
**Решение.** Единый сайт: клиент видит услуги и цены и оформляет заказ онлайн, мастер видит свою загрузку, администратор управляет каталогом и заказами.

| Роль | Что делает |
|---|---|
| Гость | Смотрит услуги, новости, контакты, отзывы, вакансии, промокоды; пользуется корзиной |
| Клиент | Создаёт заказы, видит их историю, оставляет отзывы |
| Мастер | Видит свои заказы и их распределение по статусам |
| Администратор (superuser) | CRUD услуг и запчастей, создание заказов с любым статусом, статистика, Django-админка |

## Стек технологий

| Слой | Технологии |
|---|---|
| Язык | Python 3.11+ |
| Фреймворк | Django 5.1 (MTV), Django Templates |
| СУБД | SQLite (локально) / PostgreSQL (через `DATABASE_URL`, `dj-database-url`, `psycopg2`) |
| Статика и деплой | WhiteNoise, Gunicorn, Docker (Render: `*.onrender.com`) |
| Библиотеки | Pillow (изображения), matplotlib (график статистики), requests (внешние API) |
| Тесты | pytest, pytest-django, pytest-cov, responses |

## Архитектура

```mermaid
flowchart TB
    Browser["Браузер"] --> WSGI["Gunicorn + WhiteNoise"]
    WSGI --> MW["Middleware: сессии, CSRF, auth, messages"]
    MW --> URLS["mysite/urls.py → core/urls.py"]
    URLS --> Views["core/views.py"]
    Views --> Forms["core/forms.py"]
    Views --> Models["core/models.py (ORM)"]
    Views --> Templates["core/templates/*"]
    Forms --> Models
    Models --> DB[("SQLite / PostgreSQL")]
    Models --> Media[("media/ — загруженные изображения")]
    Views -->|"HTTP GET, timeout 5 c"| Weather["wttr.in — погода"]
    Views -->|"HTTP GET, timeout 5 c"| FX["exchangerate-api.com — курсы валют"]
    Views --> Chart["matplotlib → PNG base64"]
    Templates --> Static["static/ — css, img, docs"]
```

## Модули

| Модуль | Ответственность |
|---|---|
| `mysite/settings.py` | Конфигурация: БД (SQLite или `DATABASE_URL`), статика, медиа, логирование, локаль `ru-ru`, `Europe/Minsk` |
| `mysite/urls.py` | Корневая маршрутизация: админка, `core.urls`, вход/выход, `accounts/` |
| `core/models.py` | Доменные модели: справочники (`ServiceType`, `CarType`, `Specialization`, `PartType`), `Service`, `Part`, `Master`, `Client`, `Order` (+`total_price`), контент (`Article`, `GlossaryEntry`, `Contact`, `Review`, `Vacancy`, `PromoCode`, `CompanyInfo`, `CompanyHistory`, `CompanyRequisites`, `Partner`), корзина (`Cart`, `CartItem`), валидаторы возраста и телефона |
| `core/forms.py` | Формы с валидацией: `ServiceForm`, `PartForm`, `OrderAdminForm`, `OrderClientForm`, `ReviewForm` |
| `core/views.py` | Контроллеры: каталоги с поиском/фильтрами/пагинацией, CRUD, заказы, кабинеты, корзина, отзывы, регистрация, статистика и интеграции |
| `core/urls.py` | Маршруты приложения |
| `core/admin.py` | Регистрация моделей в Django-админке |
| `core/templates/` | Шаблоны; `base.html` — общий каркас (меню, роли, SEO-метатеги) |
| `static/`, `media/` | Статика (CSS, логотипы, PDF реквизитов) и пользовательские загрузки |
| `tests/` | Модульные, интеграционные и сценарные тесты |

## Точки интеграции

| Что | Как |
|---|---|
| БД | Django ORM; SQLite по умолчанию, PostgreSQL при заданной `DATABASE_URL` |
| Внешние сервисы | `https://wttr.in/Minsk?format=j1` (погода), `https://api.exchangerate-api.com/v4/latest/USD` (курсы); таймаут 5 с, при сбое блок на странице статистики просто не показывается |
| Файловая система | `media/` (фото мастеров, статьи, логотипы партнёров, контакты), `static/` |
| Логи | `logging` → консоль, уровень INFO |

## Сборка и запуск

```bash
# 1. Окружение
python -m venv .venv
.venv\Scripts\activate            # Windows;  Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

# 2. База данных и администратор
python manage.py migrate
python manage.py createsuperuser

# 3. Запуск
python manage.py runserver        # http://127.0.0.1:8000/
```

Переменные окружения: `DATABASE_URL` — строка подключения к PostgreSQL (если не задана — SQLite `db.sqlite3`, `DEBUG=True`; если задана — `DEBUG=False`).

Docker (проверьте команды по вашим `Dockerfile` / `docker-compose.yml`):

```bash
docker compose up --build
```

Роли «мастер» и «клиент» создаются через Django-админку (`/admin/`): пользователь + профиль `Master` / `Client`.

## Тестирование

```bash
pip install -r requirements-dev.txt
pytest                                  # модульные, интеграционные, сценарные + покрытие (htmlcov/)
playwright install chromium firefox webkit
pytest ui_tests --no-cov --browser chromium --browser firefox --browser webkit   # UI (Playwright)
newman run postman/collection.json -e postman/environment.json                    # HTTP-эндпоинты
locust -f loadtest/locustfile.py --host http://127.0.0.1:8000                      # нагрузка (см. docs/LOAD_TEST_PLAN.md)
ruff check .                            # линтер
```

Запускайте без `DATABASE_URL`, чтобы тесты шли на SQLite. Порог покрытия (≥ 70 %) проверяется по отчёту; миграции, `apps.py`, конфигурация и сами тесты исключены (`.coveragerc`).

## Документация

- [Спецификация требований](docs/REQUIREMENTS.md)
- [Жизненный цикл заказа](docs/ORDER_LIFECYCLE.md)
- [Найденные дефекты](ISSUES.md), [подробное описание](docs/DEFECTS.md)
- [План тестирования](docs/TEST_PLAN.md), [чек-лист](docs/CHECKLIST.md), [тест-кейсы](docs/TEST_CASES.md)
- [Вёрстка и совместимость](docs/UI_COMPAT.md), [HTTP-тесты Postman](docs/API_TESTING.md), [безопасность](docs/SECURITY_CHECKS.md)
- [План нагрузки](docs/LOAD_TEST_PLAN.md), [результаты нагрузки](docs/LOAD_TEST_RESULTS.md)
- [Отчёт линтера](docs/LINT_REPORT.md), [матрица трассируемости](docs/TRACEABILITY.md)
