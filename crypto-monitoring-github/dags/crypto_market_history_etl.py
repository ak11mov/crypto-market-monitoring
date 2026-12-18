"""
Ручной DAG для загрузки исторических данных CoinGecko примерно за 30 дней.
Совместимость: Apache Airflow 2.10.5.
"""
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import psycopg2
from airflow.decorators import dag, task

PROJECT_DIR = Path(os.getenv("CRYPTO_PROJECT_DIR", "/home/akimov/crypto-monitoring"))
SCRIPT_PATH = PROJECT_DIR / "scripts" / "fetch_crypto_history.py"


@dag(
    dag_id="crypto_market_history_etl",
    description="Загрузка исторических данных CoinGecko в PostgreSQL",
    schedule=None,
    start_date=datetime(2026, 10, 1),
    catchup=False,
    default_args={
        "owner": "akimov",
        "retries": 1,
        "retry_delay": timedelta(minutes=5),
    },
    tags=["crypto", "history", "etl", "coingecko"],
)
def crypto_market_history_etl():

    @task
    def fetch_history():
        if not SCRIPT_PATH.exists():
            raise FileNotFoundError(f"Не найден ETL-скрипт: {SCRIPT_PATH}")
        result = subprocess.run(
            [sys.executable, str(SCRIPT_PATH)],
            cwd=str(PROJECT_DIR),
            env=os.environ.copy(),
            capture_output=True,
            text=True,
            timeout=3600,
        )
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print(result.stderr)
        if result.returncode != 0:
            raise RuntimeError(
                f"Историческая загрузка завершилась с кодом {result.returncode}"
            )

    @task
    def check_history():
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
            connect_timeout=10,
        )
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT COUNT(*), COUNT(DISTINCT coin_id),
                           MIN(observed_at), MAX(observed_at)
                    FROM public.crypto_market_history;
                """)
                total, coins, first_seen, last_seen = cur.fetchone()
                print(f"Всего исторических записей: {total}")
                print(f"Уникальных криптовалют: {coins}")
                print(f"Первая точка: {first_seen}")
                print(f"Последняя точка: {last_seen}")
                if not total or not coins:
                    raise ValueError("Таблица crypto_market_history пуста")
        finally:
            conn.close()

    fetch_history() >> check_history()


crypto_market_history_etl()
