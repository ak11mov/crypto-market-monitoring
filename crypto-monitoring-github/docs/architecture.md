# Архитектура

## Поток текущих данных
CoinGecko `/coins/markets` → `scripts/fetch_crypto.py` → `crypto_market_data`.

## Поток исторических данных
CoinGecko `/coins/markets` → список монет → `/coins/{id}/market_chart?days=30` → `scripts/fetch_crypto_history.py` → `crypto_market_history`.

## DAG
- `crypto_market_etl`: ежечасный запуск; задачи `fetch_data` и `check_data`.
- `crypto_market_history_etl`: ручной запуск; задачи `fetch_history` и `check_history`.

## Аналитика
Целевая схема предполагает чтение DataLens непосредственно из PostgreSQL. Для облачного DataLens PostgreSQL должен быть сетево доступен. CSV допустим как временный демонстрационный канал, если прямое соединение не настроено.
