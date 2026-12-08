-- Example atomic operation. Execute inside explicit BEGIN/COMMIT; any exception rolls it all back.
BEGIN;
SAVEPOINT before_posting;
-- INSERT INTO inventory_movements(...) VALUES (...);
-- INSERT INTO audit_logs(...) VALUES (...);
-- On a failed validation: ROLLBACK TO SAVEPOINT before_posting; then ROLLBACK;
ROLLBACK;
-- For concurrent position changes: SELECT ... FOR UPDATE on a dedicated position row,
-- or use SERIALIZABLE and retry SQLSTATE 40001. Never rely on an unlocked SUM as a lock.
