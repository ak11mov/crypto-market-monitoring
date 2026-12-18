"""
Загрузка исторических данных CoinGecko примерно за 30 дней.
Ключ API: CG_DEMO_API_KEY. PostgreSQL: PGHOST, PGPORT, PGDATABASE,
PGUSER, PGPASSWORD.
"""
import os
import time
from datetime import datetime, timezone

import requests
import psycopg2
from psycopg2.extras import execute_values

BASE_URL = "https://api.coingecko.com/api/v3"
API_KEY = os.getenv("CG_DEMO_API_KEY")
if not API_KEY:
    raise EnvironmentError("Не задана переменная CG_DEMO_API_KEY")
API_HEADERS = {"x-cg-demo-api-key": API_KEY}


def get_json(url, params=None):
    response = requests.get(url, params=params, headers=API_HEADERS, timeout=60)
    response.raise_for_status()
    return response.json()


def get_top_coins():
    params = {
        "vs_currency": "usd",
        "order": "market_cap_desc",
        "per_page": 10,
        "page": 1,
        "sparkline": "false",
    }
    return get_json(f"{BASE_URL}/coins/markets", params=params)


def as_map(points):
    return {int(ts): value for ts, value in points}


def get_history_for_coin(coin):
    data = get_json(
        f"{BASE_URL}/coins/{coin['id']}/market_chart",
        params={"vs_currency": "usd", "days": "30"},
    )
    prices = as_map(data.get("prices", []))
    caps = as_map(data.get("market_caps", []))
    volumes = as_map(data.get("total_volumes", []))
    common_timestamps = sorted(set(prices) & set(caps) & set(volumes))
    loaded_at = datetime.now(timezone.utc)
    result = []
    for ts in common_timestamps:
        observed_at = datetime.fromtimestamp(ts / 1000, tz=timezone.utc)
        result.append((
            coin["id"], coin.get("symbol"), coin.get("name"),
            prices[ts], caps[ts], volumes[ts], observed_at, loaded_at,
        ))
    return result


def save_history(rows):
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
    try:
        with conn:
            with conn.cursor() as cur:
                execute_values(cur, """
                    INSERT INTO public.crypto_market_history
                    (coin_id, symbol, name, current_price, market_cap,
                     total_volume, observed_at, loaded_at)
                    VALUES %s
                    ON CONFLICT (coin_id, observed_at)
                    DO UPDATE SET
                        symbol = EXCLUDED.symbol,
                        name = EXCLUDED.name,
                        current_price = EXCLUDED.current_price,
                        market_cap = EXCLUDED.market_cap,
                        total_volume = EXCLUDED.total_volume,
                        loaded_at = EXCLUDED.loaded_at
                """, rows, page_size=1000)
    finally:
        conn.close()


def main():
    coins = get_top_coins()
    all_rows = []
    for i, coin in enumerate(coins, start=1):
        print(f"[{i}/{len(coins)}] Загружаю историю: {coin['name']}")
        rows = get_history_for_coin(coin)
        all_rows.extend(rows)
        print(f"Получено точек: {len(rows)}")
        if i < len(coins):
            time.sleep(2)
    if not all_rows:
        raise RuntimeError("Исторические данные не получены")
    save_history(all_rows)
    print(f"Загружено/обновлено исторических точек: {len(all_rows)}")


if __name__ == "__main__":
    main()
