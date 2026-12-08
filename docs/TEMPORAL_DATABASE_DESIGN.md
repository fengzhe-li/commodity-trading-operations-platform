# Temporal Database Design

`temporal.contract_versions` stores business effective `[effective_from,effective_to)` and system knowledge `[recorded_from,recorded_to)` separately. `source_event` anchors lineage. A GiST exclusion constraint rejects overlapping bitemporal rectangles for the same contract. `temporal.market_prices` separately records market timestamp and ingestion timestamp. As-of reads must constrain both dimensions: effective time <= requested business time and recorded interval contains the historical knowledge cutoff. A late-arriving row with recorded time after cutoff must not appear.

The present `v_contract_as_known` is a current-knowledge convenience view, not a complete parameterized as-of API. Historical report snapshots are modeled by `audit.report_snapshots`; immutable input capture and report execution are still pending. SCD2 is represented in `warehouse.dim_product` with effective boundaries/current marker; loading and overlap checks remain pending.
