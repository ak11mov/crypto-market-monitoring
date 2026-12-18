-- Текущие показатели
SELECT * FROM public.crypto_market_data ORDER BY loaded_at DESC LIMIT 20;

SELECT COUNT(*) AS total_rows,
       COUNT(DISTINCT coin_id) AS unique_coins,
       MAX(loaded_at) AS last_update
FROM public.crypto_market_data;

-- Исторические показатели
SELECT COUNT(*) AS total_rows,
       COUNT(DISTINCT coin_id) AS unique_coins,
       MIN(observed_at) AS first_observation,
       MAX(observed_at) AS last_observation
FROM public.crypto_market_history;

SELECT * FROM public.crypto_market_history ORDER BY observed_at DESC LIMIT 20;

SELECT coin_id, symbol, name, COUNT(*) AS points_count,
       MIN(observed_at), MAX(observed_at)
FROM public.crypto_market_history
GROUP BY coin_id, symbol, name
ORDER BY name;

-- Проверка дублей по ключу исторической таблицы
SELECT coin_id, observed_at, COUNT(*)
FROM public.crypto_market_history
GROUP BY coin_id, observed_at
HAVING COUNT(*) > 1;
