-- Select the latest market quote known by a requested cutoff, without hindsight leakage.
CREATE OR REPLACE FUNCTION temporal.market_price_as_of(
    p_product_id BIGINT,
    p_currency CHAR(3),
    p_business_at TIMESTAMPTZ,
    p_known_at TIMESTAMPTZ
) RETURNS TABLE(
    price_id BIGINT,
    product_id BIGINT,
    price_at TIMESTAMPTZ,
    recorded_at TIMESTAMPTZ,
    price NUMERIC(18,6),
    currency CHAR(3),
    source TEXT
)
LANGUAGE SQL
STABLE
AS $function$
    SELECT mp.price_id, mp.product_id, mp.price_at, mp.recorded_at, mp.price, mp.currency, mp.source
    FROM temporal.market_prices mp
    WHERE mp.product_id = p_product_id
      AND mp.currency = p_currency
      AND mp.price_at <= p_business_at
      AND mp.recorded_at <= p_known_at
    ORDER BY mp.price_at DESC, mp.recorded_at DESC, mp.price_id DESC
    LIMIT 1;
$function$;

COMMENT ON FUNCTION temporal.market_price_as_of(BIGINT, CHAR, TIMESTAMPTZ, TIMESTAMPTZ)
IS 'Returns the most recent quote effective by business time and recorded by the as-known cutoff.';
