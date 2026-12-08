# Database Security Model

The API exposes a fixed set of parameterized read queries and no arbitrary SQL or mutation route. That is application-surface restriction only: in the local Compose demo, the API connects as the schema-owning `ops` login. It is **not** a least-privilege production account.

A `support_readonly` NOLOGIN role is defined in schema SQL with SELECT grants, but a separate LOGIN principal and live permission-boundary verification have not been completed. Remediation rows include approval/dry-run fields, but no approval-enforcement workflow exists. Row-level security, authentication, TLS, secret rotation, PII masking, and threat-model testing remain unimplemented. `.env` is gitignored; `.env.example` contains only a replace-before-use placeholder. Never reuse local demonstration credentials in a deployed environment.
