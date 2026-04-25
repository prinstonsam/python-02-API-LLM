# защищённый API для работы с LLM

Серверное приложение на **FastAPI**, предоставляющее защищённый API для
взаимодействия с большой языковой моделью через **OpenRouter**.
Аутентификация — **JWT (HS256)**, хранение данных — **SQLite (async,
SQLAlchemy 2.x)**, управление зависимостями — **uv**.

Архитектура с явным разделением ответственности:

```
API  →  UseCases  →  Repositories  →  DB
                  ↘  Services       →  OpenRouter
```

## Структура проекта

```
01_llm_api/
├── pyproject.toml
├── .env.example
├── README.md
├── app/
│   ├── main.py                      # сборка FastAPI, lifespan, /health
│   ├── core/
│   │   ├── config.py                # pydantic-settings → .env
│   │   ├── security.py              # bcrypt, JWT
│   │   └── errors.py                # доменные исключения
│   ├── db/
│   │   ├── base.py                  # DeclarativeBase
│   │   ├── session.py               # async engine + sessionmaker
│   │   └── models.py                # User, ChatMessage
│   ├── schemas/                     # Pydantic v2
│   │   ├── auth.py                  # RegisterRequest, TokenResponse
│   │   ├── user.py                  # UserPublic
│   │   └── chat.py                  # ChatRequest, ChatResponse, ChatMessageOut
│   ├── repositories/                # только ORM
│   │   ├── users.py
│   │   └── chat_messages.py
│   ├── services/
│   │   └── openrouter_client.py     # клиент OpenRouter
│   ├── usecases/                    # бизнес-логика
│   │   ├── auth.py
│   │   └── chat.py
│   └── api/                         # тонкие HTTP-эндпоинты
│       ├── deps.py                  # DI, OAuth2PasswordBearer
│       ├── routes_auth.py           # /auth/*
│       └── routes_chat.py           # /chat/*
└── docs/screenshots/                # скриншоты для приёмки
```

## Установка через uv

```bash
pip install uv
uv venv
source .venv/bin/activate              # macOS / Linux
# .venv\Scripts\activate.bat            # Windows

uv pip install -r <(uv pip compile pyproject.toml)
```

## Конфигурация

Скопируй `.env.example` → `.env` и подставь свои значения:

```bash
cp .env.example .env
```

Минимально нужно заполнить `OPENROUTER_API_KEY` (получить на
[openrouter.ai](https://openrouter.ai)).

```dotenv
APP_NAME=llm-p
ENV=local

JWT_SECRET=change_me_super_secret
JWT_ALG=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

SQLITE_PATH=./app.db

OPENROUTER_API_KEY=sk-or-v1-...
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_MODEL=openai/gpt-oss-20b:free
OPENROUTER_SITE_URL=https://example.com
OPENROUTER_APP_NAME=llm-fastapi-openrouter
```

### Замечание по модели

В исходном ТЗ значится `stepfun/step-3.5-flash:free`, однако на момент сдачи
работы OpenRouter перестал предоставлять эту модель: запрос к
`POST /chat/completions` возвращает `404 No endpoints found for
stepfun/step-3.5-flash:free`. Преподаватель **Илья Махорин** в общем чате
курса разрешил использовать **любую доступную бесплатную модель**.

В проекте по умолчанию используется `openai/gpt-oss-20b:free`. Поле
`OPENROUTER_MODEL` вынесено в `.env`, поэтому модель можно сменить без правки
кода. Альтернативы, проверенные «вживую»: `google/gemma-3-12b-it:free`,
`z-ai/glm-4.5-air:free`. Актуальный список free-моделей доступен через
`GET https://openrouter.ai/api/v1/models` (фильтр `id endswith ":free"`).

## Запуск

```bash
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

После запуска:
- Swagger UI — <http://127.0.0.1:8000/docs>
- ReDoc — <http://127.0.0.1:8000/redoc>
- Health-check — <http://127.0.0.1:8000/health>

Таблицы SQLite создаются автоматически при старте (`Base.metadata.create_all`
в `lifespan`).

## Эндпоинты

| Метод  | Путь                | Описание                                | Auth |
|--------|---------------------|-----------------------------------------|------|
| GET    | `/health`           | Проверка работоспособности              | —    |
| POST   | `/auth/register`    | Регистрация пользователя                | —    |
| POST   | `/auth/login`       | Логин (OAuth2 password flow), JWT       | —    |
| GET    | `/auth/me`          | Профиль текущего пользователя           | JWT  |
| POST   | `/chat`             | Запрос к LLM с учётом истории диалога   | JWT  |
| GET    | `/chat/history`     | История диалога текущего пользователя   | JWT  |
| DELETE | `/chat/history`     | Очистить историю текущего пользователя  | JWT  |

## Линтинг

```bash
uv run ruff check
# All checks passed!
```

## Демонстрация работы

Все скриншоты сняты с email `student_samsonov@email.com` (требование
приёмки). Файлы — в `docs/screenshots/`.

### 1. Регистрация пользователя — `POST /auth/register`

![register](docs/screenshots/01_register.png)

Запрос с `email = student_samsonov@email.com` и валидным паролем →
`201 Created`, в ответе публичная схема пользователя (`id`, `email`, `role`),
пароль возвращается **только** в виде bcrypt-хеша в БД.

### 2. Логин — `POST /auth/login`

![login](docs/screenshots/02_login.png)

OAuth2 password flow: `username` = email, `password` = пароль. Ответ — JWT
access token (HS256, payload содержит `sub`, `role`, `iat`, `exp`).

### 3. Авторизация в Swagger через кнопку Authorize

![authorize](docs/screenshots/03_authorise.png)

После нажатия Authorize Swagger автоматически подставляет заголовок
`Authorization: Bearer <token>` ко всем защищённым ручкам.

### 4. Запрос к LLM — `POST /chat`

![chat](docs/screenshots/04_chat.png)

Модель `openai/gpt-oss-20b:free` через OpenRouter. История пользователя
автоматически подмешивается в `messages` (управляется параметром
`max_history`).

### 4.b Контекст диалога — повторный `POST /chat`

![chat-followup](docs/screenshots/04_chat_additional.png)

Демонстрация, что история действительно подмешивается: модель «помнит»
информацию из предыдущего сообщения.

### 5. История диалога — `GET /chat/history`

![history](docs/screenshots/05_history.png)

Возвращаются сообщения **только текущего пользователя** (фильтрация по
`user_id` из JWT). Записи разных пользователей не смешиваются.

### 6. Очистка истории — `DELETE /chat/history`

![delete](docs/screenshots/06_delete.png)

Ответ `204 No Content`.

### 7. История после удаления — `GET /chat/history`

![empty](docs/screenshots/07_history_empty.png)

Пустой массив `[]` — подтверждение, что DELETE сработал.

## Архитектурные принципы

- **Эндпоинты «тонкие»**: вызывают usecase и преобразуют доменные
  исключения в HTTP-ответы. SQL и вызовы OpenRouter в `routes_*` отсутствуют.
- **Repositories** работают только с ORM: чтение/запись `User` и
  `ChatMessage`, никакого хеширования паролей и JWT.
- **Services** изолируют внешние интеграции: `OpenRouterClient` ничего не
  знает про БД и пользователей.
- **UseCases** содержат бизнес-логику (регистрация, логин, формирование
  контекста для LLM, последовательность сохранений) и работают только через
  репозитории/сервисы.
- **DI через `Depends`**: сессии БД, репозитории, usecase-объекты и LLM-клиент
  собираются в `app/api/deps.py`.
- **Доменные ошибки** (`AppError` и наследники) не зависят от FastAPI; их
  «перевод» в HTTP-коды происходит только в `routes_*` и `deps.py`.
