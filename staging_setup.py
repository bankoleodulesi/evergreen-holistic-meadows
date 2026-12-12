"""Initialize a dedicated synthetic-data staging database, with explicit confirmation."""
import os,getpass
os.environ['HT_DB']='postgresql'
for key,default in [('PGHOST','aws-2-us-east-1.pooler.supabase.com'),('PGPORT','5432'),('PGDATABASE','postgres'),('PGUSER','postgres.lhovuxckqtcsuyhtzfqi')]:
 os.environ[key]=input(f'{key} [{default}]: ').strip() or default
os.environ['PGSSLROOTCERT']=input('Path to trusted Supabase CA certificate: ').strip().strip('"')
if not os.path.isfile(os.environ['PGSSLROOTCERT']):raise SystemExit('Certificate file not found')
os.environ['PGPASSWORD']=getpass.getpass('Database password: ')
import database,server
with database.connect('postgresql') as c:
 print('Verified TLS connection:',c.execute('SELECT current_database()').fetchone()[0])
if input('Type INITIALIZE to create website tables in this staging database: ')=='INITIALIZE':
 server.init()
 with database.connect('postgresql') as c:
  tables=c.execute("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename").fetchall()
  print('Tables:', ', '.join(r[0] for r in tables))
else:print('No schema changes requested')
