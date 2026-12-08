CREATE TABLE IF NOT EXISTS raw.transactional_outbox(outbox_id BIGSERIAL PRIMARY KEY,event_key TEXT UNIQUE NOT NULL,aggregate_type TEXT NOT NULL,aggregate_id TEXT NOT NULL,event_type TEXT NOT NULL,payload JSONB NOT NULL,created_at TIMESTAMPTZ NOT NULL DEFAULT now(),published_at TIMESTAMPTZ,attempts INT NOT NULL DEFAULT 0 CHECK(attempts>=0));
-- Claim messages without blocking other workers; publish outside DB then mark published in a separate transaction.
BEGIN;
SELECT outbox_id,event_key,payload FROM raw.transactional_outbox WHERE published_at IS NULL ORDER BY outbox_id FOR UPDATE SKIP LOCKED LIMIT 100;
-- Application publishes and then updates published_at using a bound outbox_id list.
ROLLBACK;
-- Remedy preview is a read-only query. Mutations require approved remediation record and audited transaction.
SELECT incident_ref,status,owner,impact FROM support.support_incidents WHERE status IN ('OPEN','INVESTIGATING','REMEDIATING');
