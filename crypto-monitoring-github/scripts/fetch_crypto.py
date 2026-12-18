"""
Загрузка текущих рыночных показателей CoinGecko в PostgreSQL и CSV.
Требуются CG_DEMO_API_KEY и PGHOST/PGPORT/PGDATABASE/PGUSER/PGPASSWORD.
"""
import csv
import os
from datetime import datetime, timezone
from pathlib import Path

import requests
import psycopg2
from psycopg2.extras import execute_values

BASE_URL = "https://api.coingecko.com/api/v3"
PROJECT_DIR = Path(__file__).resolve().parents[1]
CSV_PATH = PROJECT_DIR / "data" / "crypto_market_data.csv"
API_HEADERS = {}
if os.getenv("CG_DEMO_API_KEY"):
    API_HEADERS["x-cg-demo-api-key"] = os.environ["CG_DEMO_API_KEY"]


def get_market_data():
    params = {
        "vs_currency": "usd",
        "order": "market_cap_desc",
        "per_page": 10,
        "page": 1,
        "sparkline": "false",
        "price_change_percentage": "24h",
    }
    response = requests.get(
        f"{BASE_URL}/coins/markets",
        params=params,
        headers=API_HEADERS,
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def save_csv(rows):
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "id", "symbol", "name", "current_price", "market_cap", "total_volume",
        "price_change_percentage_24h", "last_updated", "loaded_at",
    ]
    with CSV_PATH.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def load_to_postgres(rows):
    required = ["PGHOST", "PGDATABASE", "PGUSER", "PGPASSWORD"]
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise EnvironmentError("Не заданы переменные: " + ", ".join(missing))
    conn = psycopg2.connect(
        host=os.environ["PGHOST"],
        port=os.getenv("PGPORT", "5432"),
        dbname=os.environ["PGDATABASE"],
        user=os.environ["PGUSER"],
        password=os.environ["PGPASSWORD"],
        connect_timeout=15,
    )
    values = [
        (
            r["id"], r["symbol"], r["name"], r["current_price"], r["market_cap"],
            r["total_volume"], r["price_change_percentage_24h"],
            r["last_updated"], r["loaded_at"],
        )
        for r in rows
    ]
    try:
        with conn:
            with conn.cursor() as cur:
                execute_values(cur, """
                    INSERT INTO public.crypto_market_data
                    (coin_id, symbol, name, current_price, market_cap,
                     total_volume, price_change_percentage_24h, last_updated, loaded_at)
                    VALUES %s
                """, values)
    finally:
        conn.close()


def main():
    coins = get_market_data()
    loaded_at = datetime.now(timezone.utc).isoformat()
    rows = [{
        "id": coin.get("id"),
        "symbol": coin.get("symbol"),
        "name": coin.get("name"),
        "current_price": coin.get("current_price"),
        "market_cap": coin.get("market_cap"),
        "total_volume": coin.get("total_volume"),
        "price_change_percentage_24h": coin.get("price_change_percentage_24h"),
        "last_updated": coin.get("last_updated"),
        "loaded_at": loaded_at,
    } for coin in coins]
    if not rows:
        raise RuntimeError("CoinGecko вернул пустой список")
    save_csv(rows)
    load_to_postgres(rows)
    print(f"Загружено криптовалют: {len(rows)}")
    print(f"CSV сохранён: {CSV_PATH}")


if __name__ == "__main__":
    main()
