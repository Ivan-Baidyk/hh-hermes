"""hh.ru OAuth web-connector.

Тонкий коннектор: держит только OAuth-авторизацию работодателя hh.ru и
хранение/ротацию токенов. Бизнес-логика (поиск резюме, отклики, диалоги) —
в n8n или другом оркестраторе, который обращается сюда за access_token.

Безопасность:
  - логин/пароль hh.ru НЕ хранятся (запрещено п. 3.6 Условий использования API),
    только OAuth-токены;
  - client_secret и внутренний ключ — из env (.env), не в git;
  - внутренние эндпоинты (/hh/token, /hh/refresh) закрыты API-key.
"""

import base64
import hashlib
import json
import os
import secrets
import threading
import time
from datetime import datetime, timezone
from urllib.parse import urlencode

import httpx
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

app = FastAPI(title="hh.ru OAuth web-connector")

# --- Конфигурация из env ---
APP_ID = os.environ.get("HH_CLIENT_ID", "")
APP_GATE = os.environ.get("HH_APP_GATE", "")          # client_secret
PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")
DATA_PATH = os.environ.get("DATA_PATH", "/app/data/tokens.json")
GATE = os.environ.get("HH_INTERNAL_GATE", "")          # внутренний API-key

CALLBACK_PATH = "/hh/oauth/callback"
REDIRECT_URI = f"{PUBLIC_BASE_URL}{CALLBACK_PATH}"

START_URL = "https://hh.ru/oauth/authorize"
EXCHANGE_URL = "https://api.hh.ru/token"

# Взаимное исключение на запись/рефреш (один процесс, один рефреш).
_lock = threading.Lock()


def _load():
    if os.path.exists(DATA_PATH):
        try:
            with open(DATA_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def _save(data):
    d = os.path.dirname(DATA_PATH)
    if d:
        os.makedirs(d, exist_ok=True)
    tmp = DATA_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, DATA_PATH)


def _pkce_verifier():
    return secrets.token_urlsafe(64)


def _pkce_challenge(verifier):
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def _exchange(form):
    try:
        r = httpx.post(EXCHANGE_URL, data=form, timeout=30)
    except httpx.HTTPError as e:
        raise HTTPException(status_code=502, detail="exchange failed: " + str(e))
    if r.status_code != 200:
        raise HTTPException(status_code=400, detail="hh.ru token error: " + r.text)
    return r.json()


def _store_tokens(tok):
    data = _load()
    data["access_token"] = tok["access_token"]
    data["refresh_token"] = tok.get("refresh_token", data.get("refresh_token"))
    data["token_type"] = tok.get("token_type", "bearer")
    data["expires_at"] = time.time() + int(tok.get("expires_in", 1200))
    data["obtained_at"] = datetime.now(timezone.utc).isoformat()
    _save(data)


def _get_valid_access_token(force=False):
    with _lock:
        data = _load()
        expires_at = data.get("expires_at", 0)
        refresh_token = data.get("refresh_token")
        if not force and data.get("access_token") and expires_at > time.time() + 60:
            return data
        if not refresh_token:
            raise HTTPException(
                status_code=401,
                detail="No refresh token. Run /hh/oauth/start and authorize first.",
            )
        # Рефреш: hh.ru принимает ТОЛЬКО grant_type + refresh_token (additionalProperties: false).
        tok = _exchange({"grant_type": "refresh_token", "refresh_token": refresh_token})
        _store_tokens(tok)
        return _load()


def _require_internal(request: Request):
    auth = request.headers.get("Authorization", "")
    key = auth[7:] if auth.startswith("Bearer ") else ""
    if not key:
        key = request.headers.get("X-API-Key", "")
    if not GATE or key != GATE:
        raise HTTPException(status_code=401, detail="Unauthorized")


@app.get("/")
def index():
    return HTMLResponse(
        "<h2>hh.ru OAuth web-connector</h2>"
        "<p>Redirect URI: <code>{}</code></p>"
        "<p><a href='/hh/oauth/start'>Начать OAuth-авторизацию</a> (после регистрации приложения)</p>"
        "<p>Статус: <a href='/hh/health'>/hh/health</a></p>".format(REDIRECT_URI)
    )


@app.get("/health")
def health():
    return {"status": "ok", "service": "hh-oauth"}


@app.get("/hh/oauth/start")
def oauth_start():
    state = secrets.token_urlsafe(16)
    verifier = _pkce_verifier()
    challenge = _pkce_challenge(verifier)
    with _lock:
        data = _load()
        data.setdefault("pending", {})[state] = verifier
        _save(data)
    params = {
        "response_type": "code",
        "client_id": APP_ID,
        "state": state,
        "redirect_uri": REDIRECT_URI,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    return RedirectResponse(f"{START_URL}?{urlencode(params)}")


@app.get(CALLBACK_PATH)
def oauth_callback(
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
):
    if error:
        return HTMLResponse(
            "<h2>Авторизация отклонена</h2><p>error: " + error + "</p>", status_code=400
        )
    if not code or not state:
        raise HTTPException(status_code=400, detail="Missing code or state")

    with _lock:
        data = _load()
        verifier = data.get("pending", {}).pop(state, None)
        _save(data)
    if verifier is None:
        raise HTTPException(status_code=400, detail="Unknown state - run /hh/oauth/start again")

    form = {
        "grant_type": "authorization_code",
        "client_id": APP_ID,
        "client_secret": APP_GATE,
        "code": code,
        "redirect_uri": REDIRECT_URI,
        "code_verifier": verifier,
    }
    tok = _exchange(form)
    with _lock:
        _store_tokens(tok)
    return HTMLResponse(
        "<h2>Авторизация успешна</h2>"
        "<p>Токены сохранены. Проверить статус: <a href='/hh/health'>/hh/health</a></p>"
    )


@app.get("/hh/token")
def get_token(request: Request):
    _require_internal(request)
    data = _get_valid_access_token()
    return JSONResponse(
        {
            "access_token": data["access_token"],
            "token_type": data.get("token_type", "bearer"),
            "expires_at": data.get("expires_at"),
        }
    )


@app.post("/hh/refresh")
def refresh(request: Request):
    _require_internal(request)
    data = _get_valid_access_token(force=True)
    return JSONResponse({"status": "ok", "expires_at": data.get("expires_at")})


@app.get("/hh/health")
def token_health():
    data = _load()
    expires_at = data.get("expires_at")
    return JSONResponse(
        {
            "has_tokens": bool(data.get("access_token")),
            "has_refresh_token": bool(data.get("refresh_token")),
            "expires_at": expires_at,
            "expires_in": max(0, int(expires_at - time.time())) if expires_at else None,
            "obtained_at": data.get("obtained_at"),
            "redirect_uri": REDIRECT_URI,
        }
    )
