# Project Delivery Plan and Evidence

## Milestones

- A SQL core: schemas, seeded data, diagnostics, reconciliation and database tests.
- B data engineering: bitemporal queries, reproducible reporting and dimensional warehouse loads.
- C systems engineering: real concurrent schedules, query plans, monitoring and backup/restore drills.
- D delivery: APIs, dashboard, role verification, CI and SQL Server comparison.
- E independent review: SQL/financial, temporal, concurrency/recovery, evidence/reproducibility passes.

Current state (2026-12-08): PostgreSQL 16.15 ARM64 runs in Compose; schema scripts 001–011 applied locally, deterministic 1m dataset loaded, 34 backend tests pass locally, and CI run `47975725044` on `1048152` verified clean-volume schemas 001–011 and 33 tests with frontend tests/build and browser E2E. The deadlock regression is in the next CI run. The v1.1.0 tag has 28 backend tests; V1.0 has 25. The warehouse fact loader reconciled 1,000,002 source trades across 20 batches. Post-release main adds partial-payment and combined-group candidate reconciliation plus immutable temporal contract snapshots, market price known-at selection, and isolation anomaly coverage. Advanced requirements listed below remain open.

## Prioritised backlog

| Priority | Item | Acceptance | Status |
|---|---|---|---|
| P0 | Start PostgreSQL 16 and apply all schema files | clean DDL pass, catalog assertions | passed on main and fresh documented Compose setup |
| P0 | DB integration tests for constraints, ledger, reservation, operational/payment reconciliation, support role and warehouse loader | actual PostgreSQL pass output | 34 passed locally; clean-volume CI run `47975725044` verified schemas 001–011 and 33 tests; deadlock test awaits CI; v1.1.0 has 28 |
| P1 | full reconciliation workflow and independent verifier | manifest/control totals and row proof | core repeatable 4-category run verified at 1m; exact single-payment and grouped settlement candidate checks verified; fuzzy matching, tolerances and complete financial controls remain open |
| P1 | full incident injection and safe remediation workflow | before/after, rollback, audit regression | incomplete |
| P1 | temporal cutoff and late-arrival tests | prove future knowledge excluded and preserve report inputs | contract as-of and immutable contract snapshot regressions pass; broader temporal report families remain open |
| P2 | warehouse incremental load and SCD2 tests | idempotent rerun, reconciliation | trade fact loader passed 1m source-target controls; load-date Type 2 product versioning implemented; corrections and full domain coverage remain open |
| P2 | concurrency schedules and retries | separate PostgreSQL connections, SQLSTATE evidence | reservation race, write-skew/40001 prevention, and repeated deadlock/40P01 verified; application retry and lost-update coverage remain open |
| P2 | broader performance and recovery drills | plans and medians recorded; 50k logical restore verified; WAL/PITR and larger-scale recovery remain open |
| P3 | SQL Server module and verified dialect parity | real SQL Server execution | scripts unverified |
| P3 | auth/RLS and approval-backed remediation | role-based integration tests | incomplete |

## Responsibility matrix (proposed, not real participants)

| Work | Product/business owner | Data/DB engineer | Support operator | Reviewer |
|---|---|---|---|---|
| Define tolerances / contract rules | A | C | C | I |
| Schema and diagnostic query | C | R/A | C | I |
| Incident evidence | I | C | R/A | I |
| Data-changing remediation | A | R | R | C |
| Release readiness | A | R | C | C |

R=responsible, A=accountable, C=consulted, I=informed. Roles are illustrative, not claims of stakeholder participation.

## Risk register

| Risk | Effect | Mitigation / current state |
|---|---|---|
| No full historical/production parity evidence | additional defects may remain | keep limitations and roadmap explicit |
| Synthetic assumptions hide unit conversion/legal complexity | incorrect production inference | state limitations, never reuse as production |
| FX/ledger simplification | false financial assurance | explicit simplified model; no compliance claim |
| No API authentication or role-verification suite | unsafe for production access | fixed read-only SQL only; add roles/auth before deployment |
| No full audit-proof remediation flow | unsafe changes | API read-only; manual execution not prod-authorized |

## Change request template

ID/date/requester; business reason; affected contract/trade refs; requested behavior; quantity/currency/time scope; SQL/schema/API impact; risk and rollback; acceptance checks; approver; implementation and verification evidence.

## Incident escalation matrix

| Severity | Example | Response target (demo policy) | Escalate |
|---|---|---|---|
| SEV1 / P1 | broad inventory/settlement integrity or unavailable critical flow | immediate containment and incident lead | business owner + DB lead |
| SEV2 / P2 | material subset impact or batch delay beyond SLA | prompt investigation | workflow owner |
| SEV3 / P3 | bounded record discrepancy with workaround | same business day | support lead if not resolved |
| SEV4 / P4 | cosmetic/report-only issue | backlog | product owner |

Targets are illustrative, not contractual SLAs.

## UAT scenarios and release readiness

UAT: partial receipt leaves open quantity; repeated event does not double-book; missing invoice appears in exception report; split payments reduce outstanding; duplicate bank reference is blocked; invalid state transition rejected; ledger imbalance cannot post; historical report cutoff excludes later-recorded amendment. Core database workflows have test evidence, but full business UAT and advanced workflows remain pending.

Release checklist: PostgreSQL 16 supported; clean migration/load; tests pass with counts; backup/restore evidence attached; no secrets in repo; role grants verified; no unresolved SEV1/SEV2; rollback/recovery path reviewed; docs and feature matrix match actual evidence. Current release is not production-ready.
