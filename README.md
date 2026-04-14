# Upbit Listing Sniper

Минимально-латентный Python-бот для детекта новых листингов на Upbit (KR) и мгновенной отправки уведомлений в Telegram.

## Архитектура

```
upbit_sniper/
├── main.py              entrypoint, asyncio.gather двух watcher'ов
├── config.py            env vars, константы (URLs, UA-пул, headers)
├── http_client.py       shared httpx.AsyncClient + UA rotation + retry/backoff
├── state.py             SQLite persistence (markets, notices)
├── telegram_notify.py   fire-and-forget sendMessage через httpx
└── watchers/
    ├── market_api.py    опрос /v1/market/all, diff по symbol
    └── notice_page.py   опрос api-manager.upbit.com/api/v1/announcements, diff по id
```

Два независимых источника: `market_api` фиксирует факт открытия торгов, `notice_page` ловит анонс за 10–60 минут до старта (главный edge).

## Установка

```bash
cd upbit_sniper
python3.10 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Настройка

1. Создайте Telegram-бота через [@BotFather](https://t.me/BotFather) → получите `TELEGRAM_BOT_TOKEN`.
2. Добавьте бота в канал/группу/чат. Получите `chat_id` через [@userinfobot](https://t.me/userinfobot) или `https://api.telegram.org/bot<TOKEN>/getUpdates`.
3. Заполните `.env`:

| Переменная | Назначение | Дефолт |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | токен бота | — |
| `TELEGRAM_CHAT_ID` | куда слать | — |
| `POLL_INTERVAL_SEC` | период опроса, сек | `2` |
| `DB_PATH` | путь к SQLite | `./state.db` |
| `LOG_LEVEL` | `INFO`/`WARNING`/`CRITICAL` | `INFO` |

## Запуск

```bash
python main.py
```

Первый запуск — **bootstrap**: все текущие тикеры и анонсы молча записываются в БД (без спама). Последующие — боевые: отправляются только новые события.

## Формат уведомлений

```
🚨 NEW: XRP-KRW [market_api]
🚨 NEW: XYZ [notice #2345]
```

Минимум текста → минимум задержки на рендер и отправку.

## Error handling

- Retry с экспоненциальным backoff (1→30 сек) на сетевые ошибки, 429, 5xx.
- `try/except` вокруг тела каждого цикла — watcher не падает при ошибке одной итерации.
- Telegram-сбои логируются, но не блокируют основной цикл (fire-and-forget).
- Ротация User-Agent из пула (Chrome/Safari/Firefox) на каждый запрос.

## Остановка

`Ctrl+C` — graceful shutdown через SIGINT.
