# Independent Validation Report

The deterministic generator uses seed 20261207 and emits expected invoice-presence and delivery-total results alongside a SHA-256 manifest. The 1,000,000-row generator output loaded into PostgreSQL staging and linked relational tables. The actual PostgreSQL test suite compared SQL-observed results against independently generated expectations and Decimal-based checks; it passed with the same 25-test suite at 50,000 rows in a fresh-volume smoke project and at 1,000,000 rows in the main database.

This is evidence for the covered generated dataset and invariant cases, not a comprehensive proof. Property-based fuzzing, broad randomized correction/timezone cases, cross-engine comparisons, and the full range of failure schedules remain future work. All records are synthetic.
