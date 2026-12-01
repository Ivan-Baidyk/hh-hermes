# hh.ru Рекрутинговая автоматизация (Employer API)

Навык для ИИ-агента: работа с hh.ru Employer API — отклики, диалоги, скрининг резюме,
выгрузка данных. Требует развёрнутого OAuth-веб-коннектора (см. INSTALL.md).

## Общая модель

- База API: `https://api.hh.ru`. Заголовки: `Authorization: Bearer <token>`, обязательный `User-Agent`.
- Полная документация: `https://api.hh.ru/openapi/redoc`, спецификация `https://api.hh.ru/openapi/specification/public`, репо `https://github.com/hhru/api`.

## Авторизация (OAuth 2.0)

- Приложение регистрируется на `https://dev.hh.ru` (модерация до 15 раб. дней).
- Два уровня: **приложение** (`client_credentials`) — только публичные методы; **пользователь** (`authorization_code`) — методы работодателя (`emp`).
- Проверка токена: `GET /me`.
- Авторизация: `GET https://hh.ru/oauth/authorize?response_type=code&client_id=…&state=…&redirect_uri=…` (+ PKCE `code_challenge`/`code_challenge_method=S256`).
- Обмен кода: `POST https://api.hh.ru/token` (form-urlencoded). ⚠️ токен-эндпоинт именно `api.hh.ru/token`, НЕ `hh.ru/oauth/token`.
- `refresh_token` **одноразовый**, работает только после истечения `access_token`.
- Рефреш принимает **только** `grant_type=refresh_token` + `refresh_token` (без `client_secret`).

## Вебхуки (основной вход для агента)

- `POST /webhook/subscriptions` — подписка `{"url": "…", "actions": [{"type": "…"}]}`.
- Один URL на приложение/пользователя.
- Callback — POST JSON; отвечать `2xx` или `409` (дубликат) **за 5 секунд**.
- Дубликаты возможны → идемпотентность по полю `id`.
- Вебхуки **НЕ гарантируют доставку** → polling-фолбэк.
- События: `NEW_RESPONSE_OR_INVITATION_VACANCY` (отклик ИЛИ приглашение), `NEW_NEGOTIATION_VACANCY`, `NEGOTIATION_EMPLOYER_STATE_CHANGE`, `CHAT_MESSAGE_CREATED/EDITED/DELETED`, `CHAT_CREATED`, `VACANCY_ARCHIVATION/CHANGE/PROLONGATION/PUBLICATION_FOR_VACANCY_MANAGER`.
- Payload отклика: `{ chat_id, topic_id, resume_id, vacancy_id, employer_id, response_date }` (внутри `payload`).

## Отклики / приглашения (negotiations)

- `GET /negotiations?vacancy_id={id}` — коллекции + состояния работодателя.
- `GET /negotiations/{collection}?vacancy_id={id}` — список откликов.
- `GET /negotiations/{nid}` — один отклик (поле `actions`).
- Смена состояния: действие из `actions` — `PUT /negotiations/{collection}/{nid}` (`interview`, `discard_by_employer`, `offer`, `hired`).
- Приглашение: `POST /negotiations/phone_interview?resume_id=&vacancy_id=&message=` (или действие из `negotiations_actions`).
- Прочитанным: `POST /negotiations/topics/read`.

## Сообщения — использовать Чаты (старые /negotiations/{nid}/messages устарели)

- `GET /common/chats/{chat_id}/messages` — чтение (`limit` ≤ 50).
- `POST /common/chats/{chat_id}/messages` — отправка: тело `{ "text": …, "idempotency_key": UUID, "is_automated": true }`. `is_automated` обязателен для AI-сообщений.
- `GET /common/chats/{chat_id}/write_possibility` — можно ли писать (`in_a_row_limit` — нельзя два подряд).

## Резюме (платный доступ к базе)

- `GET /resumes` — поиск по базе (нужен платный доступ; проверить `get-payable-api-method-access`). Контактные поля в выдаче = null.
- `GET /resumes/{id}` — полное резюме (опыт, навыки, образование) **без списания контактов**.
- Контакты — через action-ссылки: `actions.get_with_contact.url` или `actions.download_with_contact.*` (списывает 1 контакт).
- Если соискатель откликнулся первым — контакты без списания.
- Проверять `hidden_fields` ДО списания (анонимные резюме останутся null).

## Вакансии

- `GET /vacancies` / `GET /vacancies/{id}`, `POST /vacancies`, `PUT /vacancies/{id}`, продление, архивация.
- `GET /employers/{id}/vacancies/active`, `GET /vacancies/{id}/stats`, `/visitors`, черновики `/vacancies/drafts`.

## Статистика

- `GET /employers/{id}/negotiations_statistics` — статистика работодателя.
- `GET /employers/{id}/managers/{manager_id}/negotiations_statistics` — по менеджеру.

## Ключевые ошибки

| Код | type/value | Что делать |
|---|---|---|
| 400 | bad_user_agent | добавить заголовок `User-Agent` |
| 403 | oauth / token_expired | обновить access_token |
| 403 | api_access_payment | не куплен платный доступ |
| 403 | resumes / view_limit_exceeded | дневной лимит просмотра |
| 403 | negotiations / in_a_row_limit | нельзя слать подряд |
| 429 | — | rate limit, бэк-офф |
| 429 | daily_resume_search_limit_* | дневной лимит поиска через API (сбрасывается раз в сутки) |

## Комплаенс

- Логин/пароль hh.ru не хранить (п. 3.6) — только OAuth-токены.
- Данные — только для найма (п. 4.5), не строить базу резюме на передачу (п. 4.3), минимизировать ПДн в LLM-запросах (п. 4.6).
