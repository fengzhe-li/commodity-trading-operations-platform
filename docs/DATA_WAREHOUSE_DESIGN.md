# Data Warehouse Design

The initial warehouse contains `warehouse.dim_time`, Type-2-shaped `dim_product`, `fact_trade` and `etl_watermarks`. `reporting.mv_trade_monthly` and reporting views provide BI-friendly datasets. A production incremental loader, SCD merge procedure, late-arriving fact logic, source-target control totals, incident facts and data lineage are not implemented. Warehouse targets are schema design evidence only until PostgreSQL execution and reconciliation tests run.
