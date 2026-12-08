-- Repeatable, exact-reference financial reconciliation. Ambiguous partial and
-- many-to-many settlement matching is deliberately left unresolved for review.
CREATE OR REPLACE FUNCTION reconciliation.run_payment_bank_checks(p_run_ref TEXT)
RETURNS BIGINT
LANGUAGE plpgsql
AS $function$
DECLARE
    v_run_id BIGINT;
    v_status TEXT;
    v_check_type TEXT;
    v_match_count BIGINT;
BEGIN
    IF current_setting('transaction_isolation') <> 'repeatable read' THEN
        RAISE EXCEPTION 'run_payment_bank_checks requires REPEATABLE READ isolation'
            USING ERRCODE = '25001';
    END IF;

    INSERT INTO reconciliation.runs(run_ref,input_manifest,status)
    VALUES (p_run_ref,jsonb_build_object(
        'check_type','INVOICE_PAYMENT_BANK_EXACT_V1',
        'snapshot_started_at',transaction_timestamp(),
        'isolation',current_setting('transaction_isolation'),
        'source_counts',jsonb_build_object(
            'invoices',(SELECT count(*) FROM finance.invoices),
            'payments',(SELECT count(*) FROM finance.payments),
            'bank_statements',(SELECT count(*) FROM finance.bank_statements))),
        'RUNNING')
    ON CONFLICT (run_ref) DO NOTHING
    RETURNING run_id INTO v_run_id;

    IF v_run_id IS NULL THEN
        SELECT r.run_id,r.status,r.input_manifest->>'check_type'
          INTO v_run_id,v_status,v_check_type
          FROM reconciliation.runs r WHERE r.run_ref=p_run_ref;
        IF v_status='COMPLETE' AND v_check_type='INVOICE_PAYMENT_BANK_EXACT_V1' THEN
            RETURN v_run_id;
        END IF;
        RAISE EXCEPTION 'run reference already exists with a different check type or incomplete status'
            USING ERRCODE='23505';
    END IF;

    -- Currency conflicts are candidates; values in unlike currencies are never summed.
    INSERT INTO reconciliation.matches
        (run_id,source_type,source_id,target_type,target_id,match_type,evidence)
    SELECT v_run_id,'PAYMENT_INVOICE_CURRENCY_MISMATCH',p.id::TEXT,
           'INVOICE',i.id::TEXT,'CANDIDATE',
           jsonb_build_object('payment_ref',p.payment_ref,'payment_currency',p.currency,
                              'invoice_no',i.invoice_no,'invoice_currency',i.currency,
                              'payment_amount',p.amount,'invoice_amount',
                              (i.quantity*i.unit_price+i.adjustment)::NUMERIC(20,2))
      FROM finance.payments p
      JOIN finance.invoices i ON i.id=p.invoice_id
     WHERE p.currency<>i.currency;

    -- Only same-currency payments participate in this overpayment control.
    WITH invoice_totals AS (
        SELECT i.id,i.invoice_no,i.currency,
               (i.quantity*i.unit_price+i.adjustment)::NUMERIC(20,2) AS invoice_amount,
               COALESCE(sum(p.amount) FILTER (WHERE p.currency=i.currency),0)::NUMERIC(20,2) AS paid_amount
          FROM finance.invoices i
          LEFT JOIN finance.payments p ON p.invoice_id=i.id
         GROUP BY i.id
    )
    INSERT INTO reconciliation.matches
        (run_id,source_type,source_id,target_type,target_id,match_type,evidence)
    SELECT v_run_id,'INVOICE_OVERPAID',x.id::TEXT,NULL,NULL,'UNRESOLVED',
           jsonb_build_object('invoice_no',x.invoice_no,'currency',x.currency,
                              'invoice_amount',x.invoice_amount,'same_currency_paid',x.paid_amount,
                              'excess',x.paid_amount-x.invoice_amount)
      FROM invoice_totals x
     WHERE x.paid_amount>x.invoice_amount;

    -- Exact external reference identifies a pair; amount/currency disagreement
    -- remains a candidate requiring review rather than a silently accepted match.
    INSERT INTO reconciliation.matches
        (run_id,source_type,source_id,target_type,target_id,match_type,amount,currency,evidence)
    SELECT v_run_id,
           CASE WHEN p.amount=b.amount AND p.currency=b.currency
                THEN 'PAYMENT_BANK_EXACT_MATCH' ELSE 'PAYMENT_BANK_REFERENCE_DISCREPANCY' END,
           p.id::TEXT,'BANK_STATEMENT',b.statement_line_id::TEXT,
           CASE WHEN p.amount=b.amount AND p.currency=b.currency
                THEN 'CONFIRMED' ELSE 'CANDIDATE' END,
           p.amount,p.currency,
           jsonb_build_object('payment_ref',p.payment_ref,'bank_reference',b.bank_reference,
                              'payment_amount',p.amount,'bank_amount',b.amount,
                              'payment_currency',p.currency,'bank_currency',b.currency,
                              'amount_delta',b.amount-p.amount,
                              'currency_matches',p.currency=b.currency)
      FROM finance.payments p
      JOIN finance.bank_statements b ON b.bank_reference=p.external_reference;

    INSERT INTO reconciliation.matches
        (run_id,source_type,source_id,target_type,target_id,match_type,evidence)
    SELECT v_run_id,'PAYMENT_MISSING_BANK_LINE',p.id::TEXT,NULL,NULL,'UNRESOLVED',
           jsonb_build_object('payment_ref',p.payment_ref,'external_reference',p.external_reference,
                              'amount',p.amount,'currency',p.currency)
      FROM finance.payments p
     WHERE NOT EXISTS (SELECT 1 FROM finance.bank_statements b
                        WHERE b.bank_reference=p.external_reference);

    INSERT INTO reconciliation.matches
        (run_id,source_type,source_id,target_type,target_id,match_type,evidence)
    SELECT v_run_id,'BANK_LINE_MISSING_PAYMENT',b.statement_line_id::TEXT,NULL,NULL,'UNRESOLVED',
           jsonb_build_object('bank_reference',b.bank_reference,'amount',b.amount,
                              'currency',b.currency,'booked_at',b.booked_at)
      FROM finance.bank_statements b
     WHERE NOT EXISTS (SELECT 1 FROM finance.payments p
                        WHERE p.external_reference=b.bank_reference);

    SELECT count(*) INTO v_match_count FROM reconciliation.matches WHERE run_id=v_run_id;
    UPDATE reconciliation.runs
       SET control_total=v_match_count,status='COMPLETE',
           input_manifest=input_manifest || jsonb_build_object(
               'completed_at',clock_timestamp(),'evidence_rows',v_match_count,
               'confirmed_matches',(SELECT count(*) FROM reconciliation.matches
                                     WHERE run_id=v_run_id AND match_type='CONFIRMED'),
               'candidate_matches',(SELECT count(*) FROM reconciliation.matches
                                     WHERE run_id=v_run_id AND match_type='CANDIDATE'),
               'unresolved_exceptions',(SELECT count(*) FROM reconciliation.matches
                                         WHERE run_id=v_run_id AND match_type='UNRESOLVED'))
     WHERE run_id=v_run_id;

    RETURN v_run_id;
END;
$function$;

COMMENT ON FUNCTION reconciliation.run_payment_bank_checks(TEXT)
IS 'Repeatable-read exact-reference invoice/payment/bank controls; mismatches and unmatched rows remain explicit evidence for human review.';
