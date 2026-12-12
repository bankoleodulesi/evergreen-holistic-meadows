# Version 1.8 — PostgreSQL evaluation candidate

The website supports an opt-in PostgreSQL adapter; SQLite remains the default. SG-SLCMS is unchanged. This candidate passed seven existing SQLite tests only. PostgreSQL execution, migration of existing records, restricted runtime roles, RLS policies and full integration remain unverified. Use a dedicated empty staging database and synthetic data only. Do not use the database owner as the production application account. No production approval.

1. Install `python -m pip install -r requirements-postgres.txt` in website.
2. Download the trusted database CA certificate from the Supabase project database SSL settings. Confirm its provenance. Use its local path when prompted.
3. Run `python staging_setup.py`. Accept or correct the displayed connection parameters, enter the certificate path and password privately. The script verifies the server certificate and hostname before asking for explicit schema initialization. Stop before typing INITIALIZE if the database is not dedicated to this evaluation. The initialization creates tables and notification triggers. It is not an existing-data import.
4. For subsequent local evaluation set HT_DB=postgresql and libpq PGHOST, PGPORT, PGDATABASE, PGUSER, PGSSLROOTCERT, PGPASSWORD in the server process environment. Never commit secrets. Use a dedicated restricted role before running the application against a shared database. Keep notification mode simulated.

PostgreSQL uses advisory transaction locks for existing BEGIN IMMEDIATE paths. Request/admission ordering uses random IDs rather than insertion order pending timestamp migration. The adapter is specific to current SQL statements, not a general SQL translator. No live database was accessed during package creation. Do not run simultaneous schema initialization and application workloads. Existing account sessions and data are not imported.
