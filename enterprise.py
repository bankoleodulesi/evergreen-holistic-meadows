"""Staff-only aggregate operational dashboard; no contact or clinical data."""
import database

def snapshot(db):
 with database.connect(db) as c:
  result={}
  for name,table in [('enquiries','requests'),('admissions','admissions'),('notifications','notifications'),('invoices','ht_invoices')]:
   result[name]={str(status):count for status,count in c.execute(f'SELECT status, COUNT(*) FROM {table} GROUP BY status')}
  result['appointments']=c.execute('SELECT COUNT(*) FROM appointments').fetchone()[0]
  result['simulated_payment_cents']=c.execute("SELECT COALESCE(SUM(amount),0) FROM ht_payments WHERE mode='simulation'").fetchone()[0]
  result['active_staff']=c.execute('SELECT COUNT(*) FROM staff_users WHERE active=1').fetchone()[0]
  return result

def unified(db, permissions):
 """Read-only dashboard; finance data requires the existing billing permission."""
 import datetime
 result={'as_of':datetime.datetime.now(datetime.timezone.utc).isoformat(),'operations':snapshot(db)}
 if 'billing' not in permissions:
  result['operations'].pop('simulated_payment_cents',None)
  result['operations'].pop('invoices',None)
 if 'providers' in permissions:
  with database.connect(db) as c:
   result['insurance_operations']={name:dict(c.execute(f'SELECT status, COUNT(*) FROM {table} GROUP BY status').fetchall()) for name,table in [('providers','provider_directory'),('documents','insurance_documents'),('authorizations','insurance_authorizations')]}
 if 'billing' in permissions:
  import revenue
  with database.connect(db) as c:
   result['finance']=revenue.snapshot(c)
 return result
