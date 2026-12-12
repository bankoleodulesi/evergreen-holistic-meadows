# Version 1.9 staging candidate
Named staff accounts are mandatory when HT_DB=postgresql and optional for offline SQLite (HT_NAMED_STAFF=1). All named staff currently have administrator privileges; no granular RBAC, MFA, external identity provider or SSO is implemented. Existing customer authentication and separate SG-SLCMS identity are retained. Staff passwords use scrypt, session tokens are hashed at rest, sessions expire after one hour, and disabling an account revokes sessions. Audit records cover provisioning, login, failed login, logout and disable; not all business actions. Local process rate limiting is inherited. HTTP cookies are for loopback evaluation only.

PowerShell, from website folder, for synthetic SQLite testing:

    $env:HT_NAMED_STAFF = '1'
    python staff_identity.py create admin@example.invalid
    python server.py --port 8080

Open http://127.0.0.1:8080/admin.html and sign in using the email and chosen password. Disable via `python staff_identity.py disable admin@example.invalid`. For PostgreSQL, first follow POSTGRES_STAGING.md and configure trusted CA and connection variables in the same shell. Do not use real patient data. PostgreSQL identity paths are not live-tested. Existing SQLite data transfer, restricted DB roles, full TLS verification on the actual server, MFA, granular permissions and production certification remain pending. Existing shared password mode remains available only for offline compatibility. Offline tests pass with inherited SQLite resource warnings.
