-- Выполнить внутри базы crypto_db.
CREATE TABLE IF NOT EXISTS public.crypto_market_data (
    id BIGSERIAL PRIMARY KEY,
    coin_id TEXT NOT NULL,
    symbol TEXT NOT NULL,
    name TEXT NOT NULL,
    current_price NUMERIC(24, 8),
    market_cap NUMERIC(30, 2),
    total_volume NUMERIC(30, 2),
    price_change_percentage_24h NUMERIC(12, 4),
    last_updated TIMESTAMPTZ,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS public.crypto_market_history (
    id BIGSERIAL PRIMARY KEY,
    coin_id TEXT NOT NULL,
    symbol TEXT NOT NULL,
    name TEXT NOT NULL,
    current_price NUMERIC(24, 8) NOT NULL,
    market_cap NUMERIC(30, 2) NOT NULL,
    total_volume NUMERIC(30, 2) NOT NULL,
    observed_at TIMESTAMPTZ NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_crypto_market_history_coin_time
ON public.crypto_market_history (coin_id, observed_at);
