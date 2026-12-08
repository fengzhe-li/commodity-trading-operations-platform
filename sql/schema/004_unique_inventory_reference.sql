-- Upgrade migration: prevent duplicate inventory events when a deterministic load is replayed.
CREATE UNIQUE INDEX IF NOT EXISTS inventory_movement_reference_uq ON inventory.inventory_movements(reference);
