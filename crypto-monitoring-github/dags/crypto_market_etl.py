"""
Airflow DAG для текущих рыночных данных. Apache Airflow 2.10.5.
PGHOST, PGPORT, PGDATABASE, PGUSER, PGPASSWORD задаются в окружении.
"""
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import psycopg2
from airflow.decorators import dag, task

PROJECT_DIR = Path(os.getenv("CRYPTO_PROJECT_DIR", "/home/akimov/crypto-monitoring"))
SCRIPT_PATH = PROJECT_DIR / "scripts" / "fetch_crypto.py"


@dag(
    dag_id="crypto_market_etl",
    description="Загрузка CoinGecko в PostgreSQL и проверка результата",
    schedule_interval="0 * * * *",
    start_date=datetime(2026, 10, 1),
    catchup=False,
    default_args={
        "owner": "akimov",
        "retries": 2,
        "retry_delay": timedelta(minutes=5),
    },
    tags=["crypto", "etl", "coingecko"],
)
def crypto_market_etl():

    @task
    def fetch_data():
        if not SCRIPT_PATH.exists():
            raise FileNotFoundError(f"Не найден ETL-скрипт: {SCRIPT_PATH}")
        result = subprocess.run(
            [sys.executable, str(SCRIPT_PATH)],
            cwd=str(PROJECT_DIR),
            env=os.environ.copy(),
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print(result.stderr)
        if result.returncode != 0:
            raise RuntimeError(f"Скрипт завершился с кодом {result.returncode}")

    @task
    def check_data():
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
                    SELECT COUNT(*), COUNT(DISTINCT coin_id), MAX(loaded_at)
                    FROM public.crypto_market_data;
                """)
                total_rows, unique_coins, last_update = cur.fetchone()
                print(f"Всего записей: {total_rows}")
                print(f"Уникальных криптовалют: {unique_coins}")
                print(f"Последняя загрузка: {last_update}")
                if not total_rows or not unique_coins:
                    raise ValueError("Таблица crypto_market_data пуста")
        finally:
            conn.close()

    fetch_data() >> check_data()


crypto_market_etl()
