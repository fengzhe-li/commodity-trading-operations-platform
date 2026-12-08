# Concurrency Experiments

The schema uses a locked `inventory.position_balances` row in `inventory.reserve_stock`; repeated request keys are unique. A verified competing-session experiment ran two independent PostgreSQL connections reserving 7 units each against a 10-unit balance. `test_inc_009_concurrent_inventory_reservation_is_serialized` observed one accepted reservation and one insufficient-stock rejection, leaving 7 reserved. The fixture and reservation rows are cleaned up after the assertion. `sql/incidents/002_transaction_safety.sql` documents `SELECT FOR UPDATE` and SERIALIZABLE retry. `sql/operations/001_monitoring.sql` finds blocking pairs.

Other competing schedules have not been run. Lost updates, write skew, deadlock reproduction, serialization retry and SQLSTATE schedules are not verified. The passing reservation test is not evidence for those isolation anomalies.
