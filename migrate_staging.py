"""Synthetic-only, empty-target migration. Stop both services before running."""
import argparse, sqlite3, os
from pathlib import Path
import database
TABLES='requests customers request_owners appointments admissions admission_events sms_optin ht_invoices ht_payments notifications staff_users staff_roles staff_mfa staff_audit sso_links'.split()
EPHEMERAL='customer_sessions staff_sessions sso_codes sso_mfa_sessions'.split()
def migrate(source, target):
    for table in TABLES+EPHEMERAL:
        if target.execute(f'SELECT count(*) FROM {table}').fetchone()[0]:
            raise ValueError('Target must be empty: '+table)
    # Disable only the application outbox triggers, within the transaction.
    for table in ('requests','admissions'):
        target.execute(f'ALTER TABLE {table} DISABLE TRIGGER ht_notify')
    counts={}
    for table in TABLES:
        cur=source.execute(f'SELECT * FROM {table}')
        cols=[d[0] for d in cur.description]
        n=0
        for row in cur:
            target.execute(f'INSERT INTO {table} ({",".join(cols)}) VALUES ({",".join("?" for _ in cols)})',tuple(row)); n+=1
        if target.execute(f'SELECT count(*) FROM {table}').fetchone()[0]!=n: raise ValueError('Count mismatch: '+table)
        counts[table]=n
    for table in ('requests','admissions'):
        target.execute(f'ALTER TABLE {table} ENABLE TRIGGER ht_notify')
    target.execute("SELECT setval(pg_get_serial_sequence('notifications','id'), COALESCE(MAX(id),1), MAX(id) IS NOT NULL) FROM notifications")
    return counts
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--synthetic-only',action='store_true',required=True);a=p.parse_args()
    if not a.source.is_file():p.error('Source file not found')
    if os.getenv('HT_DB')!='postgresql':p.error('Set HT_DB=postgresql')
    if input('Type MIGRATE EMPTY STAGING to confirm stopped services and synthetic data: ')!='MIGRATE EMPTY STAGING':raise SystemExit('Cancelled')
    from contextlib import closing
    with closing(sqlite3.connect(a.source.resolve().as_uri()+'?mode=ro',uri=True)) as src:
        src.execute('BEGIN')
        with database.connect('postgresql') as dst:
            dst.execute('SELECT pg_advisory_xact_lock(72818417)')
            result=migrate(src,dst)
    print('Committed row counts:',result)
