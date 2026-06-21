# Developer Landing API

Backend-сервис для формы обратной связи на лендинге разработчика. Сервис
валидирует обращение, ограничивает частоту запросов, анализирует комментарий с
помощью OpenAI, отправляет два email-уведомления и сохраняет результат в БД.

## Стек

- Python 3.12, FastAPI, Pydantic
- SQLAlchemy 2.0, Alembic
- PostgreSQL в Docker, SQLite для простого локального запуска
- OpenAI Responses API через `httpx`
- SMTP из стандартной библиотеки Python
- Docker и Docker Compose

## Запуск в Docker

Нужен установленный Docker с Compose.

```bash
copy .env.example .env
docker compose up --build
```

Compose запускает PostgreSQL, ждёт его готовности, выполняет
`alembic upgrade head` и поднимает API на `http://localhost:8000`.

## Локальный запуск

Нужен Python 3.12+.

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

В Linux/macOS вместо активации и копирования используются:

```bash
source venv/bin/activate
cp .env.example .env
```

Swagger UI: `http://localhost:8000/docs`

OpenAPI JSON: `http://localhost:8000/openapi.json`

Отдельного публичного деплоя нет. Для проверки предусмотрен полностью
воспроизводимый запуск через Docker Compose.

## Переменные окружения

Основные настройки находятся в `.env.example`:

| Переменная | Назначение |
|---|---|
| `DATABASE_URL` | URL SQLite/PostgreSQL для SQLAlchemy |
| `CORS_ORIGINS` | Разрешённые origins через запятую |
| `OWNER_EMAIL` | Адрес владельца сайта |
| `FROM_EMAIL` | Адрес отправителя |
| `SMTP_*` | Подключение к SMTP и TLS |
| `OPENAI_API_KEY` | Ключ OpenAI; может быть пустым |
| `OPENAI_MODEL` | Модель для анализа обращения |
| `RATE_LIMIT_REQUESTS` | Число запросов в одном окне |
| `RATE_LIMIT_WINDOW_SECONDS` | Размер окна rate limit в секундах |

Если SMTP не настроен, обращение всё равно обрабатывается, а в ответе статусы
отправки имеют значение `false`. Если ключ OpenAI отсутствует или провайдер не
отвечает, используется локальный fallback.

## Архитектура

Проект использует слоистую структуру:

```text
app/
  api/endpoints.py            # HTTP-контроллеры
  schemas/contact.py          # Pydantic-схемы и валидация
  services/                   # бизнес-логика, AI, SMTP, метрики, rate limit
  repositories/contact.py     # операции с заявками в БД
  models/contact.py           # SQLAlchemy ORM-модель
  core/config.py              # настройки из окружения
  core/db.py                  # engine и AsyncSession
  main.py                     # FastAPI, CORS, logging, error handler
alembic/                      # миграции БД
```

Поток обработки:

```text
POST /api/contact
  -> Pydantic validation
  -> rate limit handler
  -> ContactService
  -> AIService with fallback
  -> EmailService
  -> ContactRepository
  -> database
  -> ContactResponse
```

FastAPI dependency injection передаёт SQLAlchemy-сессию контроллеру. Сервис
координирует сценарий, а репозиторий отвечает за транзакцию БД. Внешние ошибки
AI и SMTP изолированы и не останавливают основной сценарий.

## API

### POST `/api/contact`

Обязательные поля:

- `name`: строка от 2 до 80 символов;
- `phone`: валидный телефон, российские номера нормализуются в E.164;
- `email`: валидный email;
- `comment`: строка от 1 до 2000 символов.

Пример запроса:

```bash
curl -X POST http://localhost:8000/api/contact \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Иван Петров",
    "phone": "+79991234567",
    "email": "ivan@example.com",
    "comment": "Срочно нужна разработка сайта и API"
  }'
```

Успешный ответ (`201 Created`):

```json
{
  "id": "3d1907f6-8873-4755-8310-8d96c96ed00d",
  "created_at": "2026-06-22T12:00:00Z",
  "message": "Contact request accepted",
  "ai": {
    "sentiment": "urgent",
    "request_type": "project",
    "suggested_reply": "Иван Петров, спасибо за обращение.",
    "provider": "openai",
    "fallback_used": false
  },
  "email": {
    "owner_sent": true,
    "user_sent": true,
    "detail": "Notifications sent"
  }
}
```

Статусы ошибок:

- `422 Unprocessable Entity`: ошибка валидации;
- `429 Too Many Requests`: превышен rate limit, есть `Retry-After`;
- `500 Internal Server Error`: необработанная внутренняя ошибка без раскрытия деталей.

### GET `/api/health`

Возвращает статус приложения.

```bash
curl http://localhost:8000/api/health
```

### GET `/api/metrics`

Возвращает число запросов, успешных и ошибочных обращений, срабатываний rate
limit и AI fallback, а также время последнего успешного обращения.

```bash
curl http://localhost:8000/api/metrics
```

## AI-интеграция

`AIService` вызывает OpenAI Responses API и выполняет сразу три функции:

- определяет тональность (`sentiment`);
- классифицирует тип обращения (`request_type`);
- генерирует короткий ответ пользователю (`suggested_reply`).

Промпт:

```text
Проанализируй обращение. Верни только JSON с полями
sentiment, request_type, suggested_reply.
<валидированное обращение в JSON>
```

При отсутствии ключа, timeout, сетевой ошибке, HTTP-ошибке или некорректном
ответе провайдера вызывается локальный fallback. Он классифицирует комментарий
по ключевым словам и формирует безопасный стандартный ответ. Поле
`fallback_used` позволяет увидеть этот режим в ответе и метриках.

## Email

После AI-анализа формируются два письма:

- владельцу: контакты пользователя, текст, тип и тональность обращения;
- пользователю: подтверждение с ответом, созданным AI или fallback.

Синхронный SMTP-клиент выполняется в thread pool и не блокирует event loop.
Ошибки SMTP логируются, но не прерывают сохранение обращения.

## Хранение и инфраструктура

- обращения: таблица `contacts` в PostgreSQL/SQLite;
- схема БД: Alembic, миграция `20260622_01`;
- запросы: `logs/requests.log`;
- ошибки приложения: `logs/app.log`;
- статистика: `data/metrics.json`;
- rate limit: `data/rate_limit.json`.

Логи, статистика и rate limit сохраняются между перезапусками контейнера через
volumes. Пароли, API-ключи и `.env` исключены из Git и Docker build context.
CORS разрешает только origins из `CORS_ORIGINS`.

## Обработка ошибок

- Pydantic и FastAPI автоматически возвращают структурированные ошибки `422`;
- rate limiter возвращает `429` и заголовок `Retry-After`;
- AI и SMTP имеют graceful fallback;
- транзакция репозитория откатывается при ошибке БД;
- глобальный handler логирует traceback и возвращает нейтральный ответ `500`;
- middleware записывает каждый запрос, включая завершившийся ошибкой.

## Что сделано с помощью AI

AI использовался для первоначального проектирования структуры FastAPI,
подготовки интеграции Responses API, Docker/Alembic-конфигурации и черновика
документации.

Примеры рабочих запросов к AI при разработке:

```text
Спроектируй простой FastAPI backend для формы обратной связи со слоями API,
services и repositories, валидацией, rate limit и глобальным error handler.

Добавь анализ тональности, классификацию обращения и генерацию ответа через
OpenAI Responses API с локальным fallback.

Подготовь асинхронный SQLAlchemy, Alembic и Docker Compose с PostgreSQL.
```

Вручную были проверены и исправлены границы слоёв, нормализация телефона,
транзакция репозитория, безопасные тексты ошибок, fallback, миграция и полный
путь запроса от API до записи в БД.
