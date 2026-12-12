"""Staging appointment pricing and manual authorization; no payer connectivity."""
import database,ht_coverage,staff_identity
DEFAULTS={'initial':(25000,30000),'follow_up':(8500,12000)}
def init(c):
 c.executescript('CREATE TABLE IF NOT EXISTS ht_rates(kind TEXT PRIMARY KEY, low INTEGER NOT NULL, high INTEGER NOT NULL); CREATE TABLE IF NOT EXISTS ht_authorizations(owner TEXT PRIMARY KEY, provider TEXT NOT NULL, status TEXT NOT NULL, reference TEXT NOT NULL); CREATE TABLE IF NOT EXISTS ht_invoice_types(invoice TEXT PRIMARY KEY, kind TEXT NOT NULL);')
 for k,(lo,hi) in DEFAULTS.items():c.execute('INSERT INTO ht_rates VALUES(?,?,?) ON CONFLICT(kind) DO NOTHING',(k,lo,hi))
def handle(h,d,db):
 action=h.path.rsplit('/',1)[-1]
 with database.connect(db) as c:
  c.execute('BEGIN IMMEDIATE')
  if action=='rates':return h.reply(200,{'rates':[list(r) for r in c.execute('SELECT kind,low,high FROM ht_rates ORDER BY kind')]})
  if not h.authorized():return h.reply(401,{'error':'Sign in required'})
  who=staff_identity.principal(c,h.token());actor=who[0] if who else 'local-administrator'
  if action=='set':
   k,lo,hi=d.get('kind'),d.get('low'),d.get('high')
   if k not in DEFAULTS or type(lo) is not int or type(hi) is not int or not 0<lo<=hi<=100000000:return h.reply(400,{'error':'Invalid range'})
   c.execute('UPDATE ht_rates SET low=?,high=? WHERE kind=?',(lo,hi,k));ht_coverage.audit(c,actor,k,f'rate:{lo}:{hi}');c.commit();return h.reply(200,{'ok':True})
  if action=='authorize':
   owner,status,ref=d.get('owner'),d.get('status'),d.get('reference','')
   if not isinstance(owner,str) or status not in ('pending','manual_approved','manual_declined') or not isinstance(ref,str) or len(ref)>80 or (status=='manual_approved' and not ref.strip()):return h.reply(400,{'error':'Invalid authorization'})
   row=c.execute('SELECT provider FROM ht_coverage WHERE owner=? AND provider<>?',(owner,'Self-pay')).fetchone()
   if not row:return h.reply(404,{'error':'Insurance preference not found'})
   c.execute('INSERT INTO ht_authorizations VALUES(?,?,?,?) ON CONFLICT(owner) DO UPDATE SET provider=excluded.provider,status=excluded.status,reference=excluded.reference',(owner,row[0],status,ref));ht_coverage.audit(c,actor,owner,'authorization:'+status);c.commit();return h.reply(200,{'ok':True})
  if action=='list':return h.reply(200,{'records':[list(r) for r in c.execute('SELECT owner,provider,status,reference FROM ht_authorizations ORDER BY owner LIMIT 500')]})
  return h.reply(404,{'error':'Not found'})
