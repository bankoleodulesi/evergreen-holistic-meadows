"""Internal tracking of externally communicated decisions; no live payer integration."""
import secrets, datetime, re
PATH='/api/admin/insurance-authorizations'
FIELDS=('id','provider_id','case_ref','status','decision_ref','created','updated')
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def init(c):
 c.execute('CREATE TABLE IF NOT EXISTS insurance_authorizations(id TEXT PRIMARY KEY,provider_id TEXT NOT NULL,case_ref TEXT NOT NULL,status TEXT NOT NULL,decision_ref TEXT NOT NULL,created TEXT NOT NULL,updated TEXT NOT NULL)')
 c.execute('CREATE TABLE IF NOT EXISTS insurance_authorization_audit(id TEXT PRIMARY KEY,authorization_id TEXT NOT NULL,actor TEXT NOT NULL,status TEXT NOT NULL,created TEXT NOT NULL)')
def listing(c): return [dict(zip(FIELDS,r)) for r in c.execute('SELECT '+','.join(FIELDS)+' FROM insurance_authorizations ORDER BY created DESC LIMIT 500')]
def ref(v):
 if not isinstance(v,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',v): raise ValueError('Use an opaque reference of 1–80 letters, digits, underscores or hyphens')
 return v
def save(c,d,actor):
 action=d.get('action'); t=now(); c.execute('BEGIN IMMEDIATE')
 if action=='create':
  p=ref(d.get('provider_id')); case=ref(d.get('case_ref'))
  if not c.execute("SELECT id FROM provider_directory WHERE id=? AND status='confirmed'",(p,)).fetchone(): raise ValueError('Confirmed provider required')
  i=secrets.token_hex(16); state='pending'; c.execute('INSERT INTO insurance_authorizations VALUES(?,?,?,?,?,?,?)',(i,p,case,state,'',t,t))
 elif action=='decision':
  i=ref(d.get('id')); state=d.get('status')
  if state not in ('approved','denied','cancelled') or d.get('attest') is not True: raise ValueError('Decision attestation required')
  evidence=ref(d.get('decision_ref'))
  if c.execute("UPDATE insurance_authorizations SET status=?,decision_ref=?,updated=? WHERE id=? AND status='pending'",(state,evidence,t,i)).rowcount!=1: raise ValueError('Unknown or closed authorization')
 else: raise ValueError('Unknown action')
 c.execute('INSERT INTO insurance_authorization_audit VALUES(?,?,?,?,?)',(secrets.token_hex(16),i,actor,state,t)); return i
