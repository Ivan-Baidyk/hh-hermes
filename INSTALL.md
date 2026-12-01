# Развёртывание с нуля (INSTALL)

Пошагово: развернуть hh.ru OAuth-коннектор и зарегистрировать приложение.

## 0. Что понадобится

- Сервер с **Docker** и **Docker Compose**.
- Домен/поддомен с HTTPS, например `hh.yourdomain.com`.
- Reverse-proxy (Nginx / Caddy / Nginx Proxy Manager), выпускающий Let's Encrypt.

## 1. Зарегистрировать приложение на dev.hh.ru

1. Зайди на https://dev.hh.ru и авторизуйся под аккаунтом **работодателя**.
2. «Создать приложение» → заполни форму:
   - **Название приложения** — любое, например «Рекрутинг-автоматизация».
   - **Redirect URI** → `https://hh.yourdomain.com/hh/oauth/callback`
     (адрес коннектора + путь `/hh/oauth/callback`).
   - **Описание** — автоматизация рекрутинга: поиск и просмотр резюме, обработка откликов, переписка.
3. Отправь заявку и дождись одобрения (обычно несколько рабочих дней, максимум 15).
4. После одобрения в кабинете появятся **client_id** и **client_secret**.

## 2. Клонировать и подготовить коннектор

```bash
git clone https://github.com/Ivan-Baidyk/hh-hermes.git
cd hh-hermes/connector
cp .env.example .env
```

## 3. Заполнить `.env`

```ini
HH_CLIENT_ID=<client_id с dev.hh.ru>
HH_APP_GATE=<client_secret с dev.hh.ru>
PUBLIC_BASE_URL=https://hh.yourdomain.com
DATA_PATH=/app/data/tokens.json
HH_INTERNAL_GATE=<сгенерированный ключ>
```

Внутренний ключ (`HH_INTERNAL_GATE`) сгенерируй:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

## 4. Запустить контейнер

```bash
docker compose up -d --build
docker compose logs -f          # убедиться, что стартовал
curl -s http://127.0.0.1:8000/health    # → {"status":"ok"}
```

## 5. Настроить reverse-proxy + HTTPS

Прокинь домен `hh.yourdomain.com` → `127.0.0.1:8000` (или контейнер `hh-oauth:8000`,
если прокси в той же docker-сети). Выпусти Let's Encrypt, включи редирект HTTP→HTTPS.

Проверка:

```bash
curl -s https://hh.yourdomain.com/hh/health
```

## 6. Пройти OAuth-авторизацию

Открой в браузере:

```
https://hh.yourdomain.com/hh/oauth/start
```

Разреши доступ под аккаунтом работодателя — коннектор сам получит и сохранит токены.
Проверка: `https://hh.yourdomain.com/hh/health` → `has_tokens: true`.

## 7. Получать токен из оркестратора (n8n / агент)

```bash
curl -s -H "X-API-Key: <HH_INTERNAL_GATE>" https://hh.yourdomain.com/hh/token
# → {"access_token": "...", "token_type": "bearer", "expires_at": ...}
```

Дальше с `access_token` (заголовок `Authorization: Bearer <access_token>` и
обязательный `User-Agent`) вызывай методы hh.ru API.

## Итог: что вносить после одобрения заявки

Только **client_id** и **client_secret** в `.env` (шаг 3). Код коннектора универсален —
менять ничего не нужно.

## Частые вопросы

- **Токен истекает?** Нет — коннектор сам продлевает его по refresh_token (ротация одноразового refresh_token).
- **Контакты кандидатов?** Просмотр резюме (опыт/навыки) — без списания. Открытие контактов — платно, поштучно.
- **Лимиты?** Поиск резюме через API имеет дневной лимит (`daily_resume_search_limit_*`), просмотр — 500/день.
