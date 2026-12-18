# Crypto Market Monitoring

Учебный ETL-проект мониторинга криптовалютного рынка.

## Стек
- Python 3.10, requests, psycopg2
- CoinGecko API
- PostgreSQL 17
- Apache Airflow 2.10.5 (WSL Ubuntu 22.04 / WSL1)
- Yandex DataLens

## Архитектура
CoinGecko API → Python ETL → PostgreSQL (`crypto_db`) → аналитический слой DataLens.
Apache Airflow запускает ETL-задачи и проверяет результат. Для Airflow используется отдельная БД метаданных `airflow_db_v2`.

## Структура
```text
crypto-monitoring/
├── dags/
│   ├── crypto_market_etl.py
│   └── crypto_market_history_etl.py
├── scripts/
│   ├── fetch_crypto.py
│   └── fetch_crypto_history.py
├── sql/
│   ├── 01_create_database.sql
│   ├── 02_create_tables.sql
│   ├── 03_dashboard_view.sql
│   └── 04_checks.sql
├── data/
├── docs/architecture.md
├── .env.example
├── .gitignore
├── requirements-etl.txt
└── README.md
```

## Установка ETL-зависимостей
```bash
python3 -m venv .venv-airflow2
source .venv-airflow2/bin/activate
pip install -r requirements-etl.txt
```

Airflow в исходном окружении проекта — 2.10.5. Устанавливать его следует отдельно с constraints для Python 3.10:
```bash
AIRFLOW_VERSION=2.10.5
PYTHON_VERSION=3.10
CONSTRAINT_URL="https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-${PYTHON_VERSION}.txt"
pip install "apache-airflow==${AIRFLOW_VERSION}" --constraint "${CONSTRAINT_URL}"
pip install apache-airflow-providers-postgres
```

## Переменные окружения
Скопируйте `.env.example` в `.env`, внесите свои значения и загрузите их в терминал:
```bash
cp .env.example .env
set -a
source .env
set +a
```
`CG_DEMO_API_KEY` — ключ CoinGecko Demo API. `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD` — параметры PostgreSQL. Не публикуйте `.env`.

## База данных
1. Подключитесь к базе `postgres` в pgAdmin и выполните `sql/01_create_database.sql` (если `crypto_db` ещё не создана).
2. Переключитесь на `crypto_db` и выполните `sql/02_create_tables.sql`.
3. При необходимости выполните `sql/03_dashboard_view.sql`.
4. Проверочные запросы находятся в `sql/04_checks.sql`.

Роль `airflow_user` должна существовать заранее. SQL-файлы не удаляют таблицы и данные.

## Ручной запуск
```bash
python scripts/fetch_crypto.py
python scripts/fetch_crypto_history.py
```
Исторический скрипт обращается к API отдельно для каждой монеты; учитывайте лимиты CoinGecko.

## Airflow
В проектной конфигурации:
- `AIRFLOW_HOME=/home/akimov/airflow2`
- DAG folder `/home/akimov/crypto-monitoring/dags`
- `LocalExecutor`
- metadata DB `airflow_db_v2`

Webserver и scheduler должны запускаться с одинаковыми переменными окружения. Пример настройки подключения к metadata DB (пароль берётся из `PGPASSWORD`, URL-кодируется):
```bash
export AIRFLOW_HOME="$HOME/airflow2"
export AIRFLOW__CORE__EXECUTOR=LocalExecutor
export AIRFLOW__CORE__DAGS_FOLDER="$HOME/crypto-monitoring/dags"
export AIRFLOW__DATABASE__SQL_ALCHEMY_CONN="$(python - <<'PY'
import os
from urllib.parse import quote_plus
password = quote_plus(os.environ["PGPASSWORD"])
print(f"postgresql+psycopg2://{os.environ['PGUSER']}:{password}@{os.environ['PGHOST']}:{os.getenv('PGPORT','5432')}/airflow_db_v2")
PY
)"
```
Проверка:
```bash
airflow db check
airflow dags list
airflow dags list-import-errors
airflow tasks list crypto_market_history_etl
```
Запуск в отдельных терминалах: `airflow scheduler` и `airflow webserver --port 8080`.

## DataLens
Целевая архитектура предусматривает прямое чтение PostgreSQL из DataLens. Для облачного DataLens нужен сетевой доступ к серверу БД и безопасная настройка разрешённых подключений. Если в демонстрационной среде используется CSV, обозначайте это как временный способ передачи данных, а не как фактически настроенное прямое соединение.

## Перед публикацией
Проверьте, что в Git не попали `.env`, API-ключи, пароли, строки подключения с паролями, дампы БД и виртуальное окружение.
