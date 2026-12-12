import database
"""Local evaluation billing. No real money or card data accepted."""
import sqlite3,secrets,datetime
import portal

def init(c):
 import claims
 claims.init(c)
 import reconciliation
 reconciliation.init(c)
 c.executescript('''CREATE TABLE IF NOT EXISTS ht_invoices(id TEXT PRIMARY KEY,owner TEXT NOT NULL,amount INTEGER NOT NULL CHECK(amount>0),description TEXT NOT NULL,status TEXT NOT NULL,created TEXT NOT NULL); CREATE TABLE IF NOT EXISTS ht_payments(id TEXT PRIMARY KEY,invoice TEXT NOT NULL UNIQUE,amount INTEGER NOT NULL,mode TEXT NOT NULL,created TEXT NOT NULL);''')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def handle(h,d,db):
 staff=h.path.startswith('/api/billing/staff/');action=h.path.rsplit('/',1)[-1]
 with database.connect(db) as c:
  c.row_factory=database.Row;c.execute('BEGIN IMMEDIATE');who=None if staff else portal.customer(h,c)
  if not (h.authorized() if staff else who):return h.reply(401,{'error':'Sign in required'})
  if action=='list':
   sql='SELECT i.*,p.id AS payment_reference,p.mode AS payment_mode, i.amount-COALESCE(p.amount,0)-COALESCE((SELECT SUM(a.amount-COALESCE((SELECT SUM(pr.amount) FROM ht_partial_reversals pr WHERE pr.allocation=a.id),0)) FROM ht_allocations a WHERE a.invoice=i.id AND a.id NOT IN (SELECT allocation FROM ht_reversals)),0) AS balance, (SELECT COUNT(*) FROM ht_allocations a WHERE a.invoice=i.id) AS allocation_count FROM ht_invoices i LEFT JOIN ht_payments p ON p.invoice=i.id';rows=c.execute(sql+' ORDER BY i.rowid DESC LIMIT 500') if staff else c.execute(sql+' WHERE i.owner=? ORDER BY i.rowid DESC LIMIT 500',(who[0],))
   return h.reply(200,{'invoices':[dict(r) for r in rows],'currency':'USD'})
  if action in ('create','simulate'):
   from reconciliation import closed
   if closed(c):return h.reply(409,{'error':'Current UTC financial month is closed'})
  if action=='create' and staff:
   owner=d.get('owner');amount=d.get('amount');desc=d.get('description')
   if not isinstance(owner,str) or type(amount) is not int or not 1<=amount<=100000000 or not isinstance(desc,str) or not 1<=len(desc.strip())<=120:return h.reply(400,{'error':'Invalid invoice'})
   if not c.execute('SELECT 1 FROM customers WHERE email=?',(owner,)).fetchone():return h.reply(404,{'error':'Customer not found'})
   kind=d.get('kind','other')
   if kind not in ('initial','follow_up','other'):return h.reply(400,{'error':'Invalid appointment type'})
   if kind!='other':
    rate=c.execute('SELECT low,high FROM ht_rates WHERE kind=?',(kind,)).fetchone()
    if not rate or not rate[0]<=amount<=rate[1]:return h.reply(400,{'error':'Appointment charge outside configured range'})
   i=secrets.token_hex(16);c.execute('INSERT INTO ht_invoices VALUES(?,?,?,?,?,?)',(i,owner,amount,desc.strip(),'open',now()));
   if kind!='other':c.execute('INSERT INTO ht_invoice_types VALUES(?,?)',(i,kind))
   c.commit();return h.reply(201,{'id':i})
  if action=='simulate' and not staff:
   i=d.get('id')
   if not isinstance(i,str):return h.reply(400,{'error':'Invalid invoice'})
   row=c.execute('SELECT * FROM ht_invoices WHERE id=? AND owner=?',(i,who[0])).fetchone()
   if not row:return h.reply(404,{'error':'Not found'})
   if row['status']=='simulated_paid':return h.reply(200,{'reference':c.execute('SELECT id FROM ht_payments WHERE invoice=?',(i,)).fetchone()[0],'mode':'simulation'})
   if c.execute("SELECT 1 FROM ht_claims WHERE invoice=? AND status<>'cancelled'",(i,)).fetchone():return h.reply(409,{'error':'Invoice has an insurance claim'})
   if c.execute('SELECT 1 FROM ht_allocations WHERE invoice=?',(i,)).fetchone():return h.reply(409,{'error':'Invoice requires staff reconciliation'})
   if row['status']!='open':return h.reply(409,{'error':'Invoice not open'})
   p=secrets.token_hex(16);c.execute('INSERT INTO ht_payments VALUES(?,?,?,?,?)',(p,i,row['amount'],'simulation',now()));c.execute("UPDATE ht_invoices SET status='simulated_paid' WHERE id=?",(i,));c.commit();return h.reply(200,{'reference':p,'mode':'simulation'})
  return h.reply(404,{'error':'Not found'})
