-- Parameterized business-effective / system-known contract lookup.
CREATE OR REPLACE FUNCTION temporal.contract_terms_as_of(
    p_contract_id BIGINT,
    p_business_at TIMESTAMPTZ,
    p_known_at TIMESTAMPTZ
)
RETURNS TABLE (
    version_id BIGINT,
    contract_id BIGINT,
    effective_from TIMESTAMPTZ,
    effective_to TIMESTAMPTZ,
    recorded_from TIMESTAMPTZ,
    recorded_to TIMESTAMPTZ,
    quantity NUMERIC(18,3),
    unit_price NUMERIC(18,6),
    currency CHAR(3),
    source_event TEXT
)
LANGUAGE SQL
STABLE
AS $function$
    SELECT cv.version_id, cv.contract_id, cv.effective_from, cv.effective_to,
           cv.recorded_from, cv.recorded_to, cv.quantity, cv.unit_price,
           cv.currency, cv.source_event
    FROM temporal.contract_versions AS cv
    WHERE cv.contract_id = p_contract_id
      AND cv.effective_from <= p_business_at
      AND (cv.effective_to IS NULL OR p_business_at < cv.effective_to)
      AND cv.recorded_from <= p_known_at
      AND (cv.recorded_to IS NULL OR p_known_at < cv.recorded_to)
    ORDER BY cv.recorded_from DESC
    LIMIT 1;
$function$;

COMMENT ON FUNCTION temporal.contract_terms_as_of(BIGINT, TIMESTAMPTZ, TIMESTAMPTZ)
IS 'Returns contract terms valid at business time using only versions recorded by the requested knowledge time.';
