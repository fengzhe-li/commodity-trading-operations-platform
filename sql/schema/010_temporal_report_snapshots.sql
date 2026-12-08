-- Immutable, reproducible contract report snapshots with business and knowledge cutoffs.
CREATE TABLE audit.temporal_report_runs (
    report_run_id BIGSERIAL PRIMARY KEY,
    report_ref TEXT NOT NULL UNIQUE,
    business_at TIMESTAMPTZ NOT NULL,
    known_at TIMESTAMPTZ NOT NULL,
    query_version TEXT NOT NULL,
    manifest JSONB NOT NULL,
    row_count BIGINT NOT NULL CHECK (row_count >= 0),
    result_payload JSONB NOT NULL,
    result_hash TEXT NOT NULL,
    captured_at TIMESTAMPTZ NOT NULL DEFAULT transaction_timestamp()
);

CREATE FUNCTION audit.capture_contract_report(
    p_report_ref TEXT,
    p_business_at TIMESTAMPTZ,
    p_known_at TIMESTAMPTZ,
    p_query_version TEXT DEFAULT 'contract-asof-v1'
) RETURNS TABLE(report_run_id BIGINT, row_count BIGINT, result_hash TEXT, result_payload JSONB)
LANGUAGE plpgsql
AS $function$
DECLARE
    v_existing audit.temporal_report_runs%ROWTYPE;
    v_payload JSONB;
    v_count BIGINT;
    v_hash TEXT;
BEGIN
    IF current_setting('transaction_isolation') <> 'repeatable read' THEN
        RAISE EXCEPTION 'contract report capture requires REPEATABLE READ isolation'
            USING ERRCODE = '25001';
    END IF;
    IF p_report_ref IS NULL OR btrim(p_report_ref) = '' OR p_business_at IS NULL OR p_known_at IS NULL OR p_query_version IS NULL OR btrim(p_query_version) = '' THEN
        RAISE EXCEPTION 'report reference, cutoffs and query version are required' USING ERRCODE = '22023';
    END IF;

    PERFORM pg_advisory_xact_lock(hashtextextended(p_report_ref, 0));
    SELECT * INTO v_existing FROM audit.temporal_report_runs r WHERE r.report_ref = p_report_ref;
    IF FOUND THEN
        IF v_existing.business_at <> p_business_at OR v_existing.known_at <> p_known_at OR v_existing.query_version <> p_query_version THEN
            RAISE EXCEPTION 'report reference reused with different parameters' USING ERRCODE = '22023';
        END IF;
        RETURN QUERY SELECT v_existing.report_run_id, v_existing.row_count, v_existing.result_hash, v_existing.result_payload;
        RETURN;
    END IF;

    SELECT COALESCE(jsonb_agg(
        jsonb_build_object(
            'contract_id', c.id,
            'contract_no', c.contract_no,
            'product_code', p.code,
            'side', c.side::text,
            'effective_from', t.effective_from,
            'effective_to', t.effective_to,
            'recorded_from', t.recorded_from,
            'recorded_to', t.recorded_to,
            'quantity', t.quantity,
            'unit_price', t.unit_price,
            'currency', t.currency,
            'source_event', t.source_event
        ) ORDER BY c.id
    ), '[]'::jsonb)
    INTO v_payload
    FROM trading.contracts c
    JOIN reference.products p ON p.id = c.product_id
    JOIN LATERAL temporal.contract_terms_as_of(c.id, p_business_at, p_known_at) t ON TRUE;

    v_count := jsonb_array_length(v_payload);
    v_hash := md5(v_payload::text);
    INSERT INTO audit.temporal_report_runs(report_ref, business_at, known_at, query_version, manifest, row_count, result_payload, result_hash)
    VALUES (
        p_report_ref, p_business_at, p_known_at, p_query_version,
        jsonb_build_object('report_ref', p_report_ref, 'business_at', p_business_at, 'known_at', p_known_at,
                           'query_version', p_query_version, 'database_snapshot', transaction_timestamp()),
        v_count, v_payload, v_hash
    ) RETURNING audit.temporal_report_runs.report_run_id INTO report_run_id;
    row_count := v_count;
    result_hash := v_hash;
    result_payload := v_payload;
    RETURN NEXT;
END
$function$;

CREATE FUNCTION audit.prevent_temporal_report_mutation() RETURNS trigger
LANGUAGE plpgsql
AS $function$
BEGIN
    RAISE EXCEPTION 'captured temporal report runs are immutable' USING ERRCODE = '55000';
END
$function$;
DROP TRIGGER IF EXISTS temporal_report_runs_immutable ON audit.temporal_report_runs;
CREATE TRIGGER temporal_report_runs_immutable
BEFORE UPDATE OR DELETE ON audit.temporal_report_runs
FOR EACH ROW EXECUTE FUNCTION audit.prevent_temporal_report_mutation();

COMMENT ON FUNCTION audit.capture_contract_report(TEXT, TIMESTAMPTZ, TIMESTAMPTZ, TEXT)
IS 'Captures and hashes contract terms as of business and knowledge cutoffs; requires REPEATABLE READ and an immutable unique report reference.';
