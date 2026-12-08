# Financial Ledger Design

`ledger.accounts`, `ledger.journal_entries` and `ledger.journal_postings` form a simplified journal. Monetary values use fixed precision `NUMERIC`; each posting records transaction currency and a functional-currency conversion amount. `ledger.assert_balanced(entry_id)` requires at least two postings and equal functional debits/credits. `ledger.post_entry` locks and posts only a draft after the check. Posted entries reject mutation; `ledger.reverse_entry` creates a compensating entry with reversed debit/credit values.

Assumptions: one configured functional currency per entry, two-decimal posting precision, caller supplies reviewed FX rate, no tax, valuation, statutory chart-of-account, period close, or regulatory logic. This is an engineering demonstration, not accounting compliance. No database execution is verified yet.
