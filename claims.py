"""Internal synthetic claims register; no payer submission or settlement."""
import database,staff_identity,ht_coverage,secrets,datetime,revenue,risk
TRANSITIONS={'draft':('reviewed','cancelled'),'reviewed':('simulated_submitted','cancelled'),'simulated_submitted':('simulated_approved','simulated_denied'),'simulated_denied':('reviewed',),'simulated_approved':(),'cancelled':()}
def init(c):
 risk.init(c)
 c.execute('CREATE TABLE IF NOT EXISTS ht_claims(id TEXT PRIMARY KEY, invoice TEXT NOT NULL UNIQUE, owner TEXT NOT NULL, provider TEXT NOT NULL, amount INTEGER NOT NULL CHECK(amount>0), status TEXT NOT NULL, created TEXT NOT NULL)')
def handle(h,d,db):
 if not h.authorized():return h.reply(401,{'error':'Sign in required'})
 action=h.path.rsplit('/',1)[-1]
 if action in ('allocate','reconcile-list','finance-requests','finance-review','reverse-allocation','allocation-history','period-list','period-close','period-reopen'):
  import reconciliation
  return reconciliation.handle(h,d,db)
 with database.connect(db) as c:
  c.execute('BEGIN IMMEDIATE')
  who=staff_identity.principal(c,h.token());actor=who[0] if who else 'local-administrator'
  if action=='risk':return h.reply(200,risk.report(c))
  if action=='risk-capture':
   if not who:return h.reply(403,{'error':'Named staff required'})
   ident=risk.capture(c,actor);c.commit();return h.reply(201,{'id':ident})
  if action=='risk-history':
   before=d.get('before')
   if before is not None and (not isinstance(before,str) or len(before)!=32 or any(x not in '0123456789abcdef' for x in before)):return h.reply(400,{'error':'Invalid cursor'})
   rows=risk.history(c,before);return h.reply(200,{'records':rows,'next':rows[-1]['id'] if len(rows)==20 else None})
  if action=='denials':return h.reply(200,{'records':[list(r) for r in c.execute("SELECT subject,action,created FROM ht_coverage_audit WHERE action LIKE 'denial:%' ORDER BY created DESC LIMIT 500")]})
  if action=='periodic':
   if d.get('period') not in ('day','week','month','year'):return h.reply(400,{'error':'Invalid period'})
   return h.reply(200,revenue.periodic(c,d['period']))
  if action=='analytics':
   result=revenue.snapshot(c);result['provider_performance']=revenue.provider_performance(c);result['reversal_events']=revenue.reversal_events(c);return h.reply(200,result)
  if action=='list':return h.reply(200,{'records':[list(r) for r in c.execute('SELECT id,invoice,owner,provider,amount,status,created FROM ht_claims ORDER BY created DESC LIMIT 500')]})
  if action=='create':
   invoice=d.get('invoice')
   if not isinstance(invoice,str):return h.reply(400,{'error':'Invalid invoice'})
   row=c.execute('SELECT i.owner,i.amount,a.provider FROM ht_invoices i JOIN ht_authorizations a ON a.owner=i.owner JOIN ht_coverage v ON v.owner=i.owner AND v.provider=a.provider WHERE i.id=? AND i.status=? AND a.status=?',(invoice,'open','manual_approved')).fetchone()
   if not row:return h.reply(409,{'error':'Open invoice and current manual authorization required'})
   if c.execute('SELECT 1 FROM ht_allocations WHERE invoice=?',(invoice,)).fetchone():return h.reply(409,{'error':'Invoice already has allocations'})
   if c.execute('SELECT 1 FROM ht_claims WHERE invoice=?',(invoice,)).fetchone():return h.reply(409,{'error':'Claim already exists'})
   ident=secrets.token_hex(16);c.execute('INSERT INTO ht_claims VALUES(?,?,?,?,?,?,?)',(ident,invoice,row[0],row[2],row[1],'draft',datetime.datetime.now(datetime.timezone.utc).isoformat()));ht_coverage.audit(c,actor,ident,'claim:draft');c.commit();return h.reply(201,{'id':ident})
  if action=='update':
   ident,status=d.get('id'),d.get('status')
   if not isinstance(ident,str) or not isinstance(status,str):return h.reply(400,{'error':'Invalid claim'})
   row=c.execute('SELECT status,invoice,owner,provider FROM ht_claims WHERE id=?',(ident,)).fetchone()
   if not row:return h.reply(404,{'error':'Claim not found'})
   if status not in TRANSITIONS.get(row[0],()):return h.reply(409,{'error':'Invalid transition'})
   if status=='simulated_submitted' and not c.execute('SELECT 1 FROM ht_authorizations a JOIN ht_coverage v ON v.owner=a.owner AND v.provider=a.provider JOIN ht_invoices i ON i.owner=a.owner WHERE a.owner=? AND a.provider=? AND a.status=? AND i.id=? AND i.status=?',(row[2],row[3],'manual_approved',row[1],'open')).fetchone():return h.reply(409,{'error':'Authorization or invoice no longer valid'})
   reason=d.get('reason','')
   if status=='simulated_denied' and (not isinstance(reason,str) or reason not in ('coverage','authorization','documentation','coding','other')):return h.reply(400,{'error':'Select denial reason'})
   if status=='simulated_denied':ht_coverage.audit(c,actor,ident,'denial:'+reason)
   c.execute('UPDATE ht_claims SET status=? WHERE id=?',(status,ident));ht_coverage.audit(c,actor,ident,'claim:'+status);c.commit();return h.reply(200,{'ok':True})
  return h.reply(404,{'error':'Not found'})
