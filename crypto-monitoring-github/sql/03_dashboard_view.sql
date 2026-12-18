CREATE OR REPLACE VIEW public.crypto_market_dashboard AS
SELECT
    id, coin_id, symbol, name, current_price, market_cap, total_volume,
    price_change_percentage_24h, last_updated, loaded_at,
    ROUND((market_cap / NULLIF(total_volume, 0))::numeric, 2)
        AS market_cap_to_volume,
    ROW_NUMBER() OVER (
        PARTITION BY coin_id ORDER BY loaded_at DESC, id DESC
    ) AS update_rank
FROM public.crypto_market_data;

-- Последняя запись каждой монеты:
SELECT *
FROM public.crypto_market_dashboard
WHERE update_rank = 1
ORDER BY market_cap DESC;
