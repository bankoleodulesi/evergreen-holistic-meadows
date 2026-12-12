"""Synthetic allocation ledger; never transfers money. All amounts are cents."""
import billing,database,staff_identity,ht_coverage,secrets,datetime

def closed(c):
 return c.execute("SELECT 1 FROM ht_closed_periods WHERE period=? AND status='closed'",(billing.now()[:7],)).fetchone() is not None


def init(c):
 c.execute("CREATE TABLE IF NOT EXISTS ht_closed_periods(period TEXT PRIMARY KEY,status TEXT NOT NULL,actor TEXT NOT NULL,changed TEXT NOT NULL)")
 c.execute('CREATE TABLE IF NOT EXISTS ht_allocations(id TEXT PRIMARY KEY, invoice TEXT NOT NULL, reference TEXT NOT NULL UNIQUE, kind TEXT NOT NULL, amount INTEGER NOT NULL CHECK(amount>0), actor TEXT NOT NULL, created TEXT NOT NULL)')

 c.execute('CREATE TABLE IF NOT EXISTS ht_finance_requests(id TEXT PRIMARY KEY, invoice TEXT NOT NULL, reference TEXT NOT NULL UNIQUE, amount INTEGER NOT NULL, requester TEXT NOT NULL, reviewer TEXT, status TEXT NOT NULL, created TEXT NOT NULL, reviewed TEXT)')

 c.execute('CREATE TABLE IF NOT EXISTS ht_reversals(allocation TEXT PRIMARY KEY, actor TEXT NOT NULL, reason TEXT NOT NULL, created TEXT NOT NULL)')

 c.execute('CREATE TABLE IF NOT EXISTS ht_partial_reversals(id TEXT PRIMARY KEY, allocation TEXT NOT NULL, amount INTEGER NOT NULL CHECK(amount>0), actor TEXT NOT NULL, reason TEXT NOT NULL, created TEXT NOT NULL)')

def net_sql(alias='a'):
 return f"({alias}.amount-COALESCE((SELECT SUM(pr.amount) FROM ht_partial_reversals pr WHERE pr.allocation={alias}.id),0))"

def balance(c,invoice,amount):
 paid=c.execute('SELECT COALESCE(SUM(amount),0) FROM ht_payments WHERE invoice=?',(invoice,)).fetchone()[0]
 allocated=c.execute('SELECT COALESCE(SUM(a.amount-COALESCE((SELECT SUM(pr.amount) FROM ht_partial_reversals pr WHERE pr.allocation=a.id),0)),0) FROM ht_allocations a WHERE invoice=? AND id NOT IN (SELECT allocation FROM ht_reversals)',(invoice,)).fetchone()[0]
 return amount-paid-allocated

def handle(h,d,db):
 if not h.authorized():return h.reply(401,{'error':'Sign in required'})
 action=h.path.rsplit('/',1)[-1]
 with database.connect(db) as c:
  c.execute('BEGIN IMMEDIATE')
  who=staff_identity.principal(c,h.token());actor=who[0] if who else 'local-administrator'
  if action=='period-list':
   return h.reply(200,{'records':[list(r) for r in c.execute('SELECT period,status,actor,changed FROM ht_closed_periods ORDER BY period DESC')]})
  if action in ('period-close','period-reopen'):
   if not who or staff_identity.role(c,actor)!='administrator':return h.reply(403,{'error':'Named administrator required'})
   period=d.get('period')
   try:
    if not isinstance(period,str) or len(period)!=7 or datetime.date.fromisoformat(period+'-01').isoformat()[:7]!=period or period>billing.now()[:7]:raise ValueError()
   except ValueError:return h.reply(400,{'error':'Invalid UTC month'})
   r=c.execute('SELECT status,actor FROM ht_closed_periods WHERE period=?',(period,)).fetchone()
   if action=='period-reopen' and (not r or r[0]!='closed' or r[1]==actor):return h.reply(409,{'error':'Independent administrator required'})
   if action=='period-close' and r and r[0]=='closed':return h.reply(409,{'error':'Already closed'})
   status='closed' if action=='period-close' else 'open'
   if r:c.execute('UPDATE ht_closed_periods SET status=?,actor=?,changed=? WHERE period=?',(status,actor,billing.now(),period))
   else:c.execute('INSERT INTO ht_closed_periods VALUES(?,?,?,?)',(period,status,actor,billing.now()))
   ht_coverage.audit(c,actor,period,'period:'+status);c.commit();return h.reply(200,{'status':status})
  if action in ('allocate','reverse-allocation') or (action=='finance-review' and d.get('decision')=='approve'):
   if closed(c):return h.reply(409,{'error':'Current UTC financial month is closed'})
  if action=='reverse-allocation':
   if not who or staff_identity.role(c,actor)!='administrator':return h.reply(403,{'error':'Named administrator required'})
   ident,reason=d.get('id'),d.get('reason')
   if not isinstance(ident,str) or not isinstance(reason,str) or not 1<=len(reason.strip())<=200:return h.reply(400,{'error':'Allocation and reason required'})
   r=c.execute('SELECT a.invoice,a.actor,i.status,a.amount FROM ht_allocations a JOIN ht_invoices i ON i.id=a.invoice WHERE a.id=?',(ident,)).fetchone()
   if not r or r[1]==actor or r[2] not in ('open','simulated_reconciled') or c.execute('SELECT 1 FROM ht_reversals WHERE allocation=?',(ident,)).fetchone():return h.reply(409,{'error':'Independent administrator and unreversed allocation required'})
   previous=c.execute('SELECT COALESCE(SUM(amount),0) FROM ht_partial_reversals WHERE allocation=?',(ident,)).fetchone()[0]
   remaining=r[3]-previous
   amount=d.get('amount',remaining)
   if type(amount) is not int or not 0<amount<=remaining:return h.reply(409,{'error':'Invalid reversal amount or already reversed'})
   if previous==0 and amount==remaining:
    c.execute('INSERT INTO ht_reversals VALUES(?,?,?,?)',(ident,actor,reason.strip(),billing.now()))
   else:
    c.execute('INSERT INTO ht_partial_reversals VALUES(?,?,?,?,?,?)',(secrets.token_hex(16),ident,amount,actor,reason.strip(),billing.now()))
   c.execute("UPDATE ht_invoices SET status='open' WHERE id=?",(r[0],));ht_coverage.audit(c,actor,ident,'allocation:reversed');c.commit();return h.reply(200,{'status':'reversed'})
  if action=='allocation-history':
   start,end,query=(d.get(k,'') for k in ('start','end','query'))
   try:
    if any(not isinstance(v,str) for v in (start,end,query)) or len(query)>100:raise ValueError()
    for v in (start,end):
     if v and datetime.date.fromisoformat(v).isoformat()!=v:raise ValueError()
    if start and end and start>end:raise ValueError()
   except ValueError:return h.reply(400,{'error':'Invalid filters'})
   sql="SELECT a.id,a.invoice,a.reference,a.kind,a.amount,a.created,r.created,r.reason,CASE WHEN r.allocation IS NOT NULL THEN a.amount ELSE COALESCE((SELECT SUM(pr.amount) FROM ht_partial_reversals pr WHERE pr.allocation=a.id),0) END FROM ht_allocations a LEFT JOIN ht_reversals r ON r.allocation=a.id WHERE 1=1"
   args=[]
   if start:sql+=' AND substr(a.created,1,10)>=?';args.append(start)
   if end:sql+=' AND substr(a.created,1,10)<=?';args.append(end)
   if query:sql+=' AND (a.reference=? OR a.invoice=? OR a.id=?)';args.extend([query]*3)
   return h.reply(200,{'records':[list(r) for r in c.execute(sql+' ORDER BY a.created DESC,a.id DESC LIMIT 500',args)]})
  if action=='finance-requests':
   return h.reply(200,{'records':[list(r) for r in c.execute('SELECT id,invoice,reference,amount,requester,reviewer,status,created,reviewed FROM ht_finance_requests ORDER BY created DESC LIMIT 500')]})
  if action=='finance-review':
   if not who or staff_identity.role(c,actor)!='administrator':return h.reply(403,{'error':'Named administrator required'})
   ident,decision=d.get('id'),d.get('decision')
   if not isinstance(ident,str) or decision not in ('approve','reject'):return h.reply(400,{'error':'Invalid decision'})
   r=c.execute('SELECT invoice,reference,amount,requester,status FROM ht_finance_requests WHERE id=?',(ident,)).fetchone()
   if not r or r[4]!='pending' or r[3]==actor:return h.reply(409,{'error':'Pending request and independent reviewer required'})
   if decision=='approve':
    inv=c.execute('SELECT amount,status FROM ht_invoices WHERE id=?',(r[0],)).fetchone()
    if not inv or inv[1]!='open' or r[2]>balance(c,r[0],inv[0]) or c.execute('SELECT 1 FROM ht_allocations WHERE reference=?',(r[1],)).fetchone():return h.reply(409,{'error':'Allocation no longer valid'})
    c.execute('INSERT INTO ht_allocations VALUES(?,?,?,?,?,?,?)',(ident,r[0],r[1],'writeoff',r[2],actor,billing.now()))
    if balance(c,r[0],inv[0])==0:c.execute("UPDATE ht_invoices SET status='simulated_reconciled' WHERE id=?",(r[0],))
   c.execute('UPDATE ht_finance_requests SET reviewer=?,status=?,reviewed=? WHERE id=?',(actor,decision,billing.now(),ident))
   ht_coverage.audit(c,actor,ident,'writeoff:'+decision);c.commit();return h.reply(200,{'status':decision})
  if action=='reconcile-list':
   rows=[]
   for i,amount,status in c.execute('SELECT id,amount,status FROM ht_invoices ORDER BY created DESC,id DESC LIMIT 500'):
    rows.append([i,amount,status,balance(c,i,amount)])
   return h.reply(200,{'invoices':rows,'allocations':[list(r) for r in c.execute('SELECT invoice,reference,kind,amount,created FROM ht_allocations ORDER BY created DESC LIMIT 500')]})
  if action!='allocate':return h.reply(404,{'error':'Not found'})
  i,ref,kind,amount=(d.get(k) for k in ('invoice','reference','kind','amount'))
  if not isinstance(i,str) or not isinstance(ref,str) or not ref.strip() or len(ref)>100 or kind not in ('insurer','patient','writeoff') or type(amount) is not int or amount<=0:return h.reply(400,{'error':'Invalid allocation'})
  ref=ref.strip()
  if kind=='writeoff' and (not who or staff_identity.role(c,actor) not in ('finance','administrator')):return h.reply(403,{'error':'Named finance or administrator account required'})
  row=c.execute('SELECT amount,status FROM ht_invoices WHERE id=?',(i,)).fetchone()
  if not row:return h.reply(404,{'error':'Invoice not found'})
  if row[1]!='open' or amount>balance(c,i,row[0]):return h.reply(409,{'error':'Amount exceeds open balance'})
  if kind=='insurer' and not c.execute("SELECT 1 FROM ht_claims WHERE invoice=? AND status='simulated_approved'",(i,)).fetchone():return h.reply(409,{'error':'Approved simulated claim required'})
  if c.execute('SELECT 1 FROM ht_allocations WHERE reference=?',(ref,)).fetchone():return h.reply(409,{'error':'Duplicate reference'})
  if c.execute('SELECT 1 FROM ht_finance_requests WHERE reference=?',(ref,)).fetchone():return h.reply(409,{'error':'Reserved reference'})
  if kind=='writeoff':
   ident=secrets.token_hex(16);c.execute('INSERT INTO ht_finance_requests VALUES(?,?,?,?,?,?,?,?,?)',(ident,i,ref,amount,actor,None,'pending',billing.now(),None));ht_coverage.audit(c,actor,ident,'writeoff:requested');c.commit();return h.reply(202,{'id':ident,'status':'pending'})
  ident=secrets.token_hex(16);c.execute('INSERT INTO ht_allocations VALUES(?,?,?,?,?,?,?)',(ident,i,ref,kind,amount,actor,billing.now()))
  if balance(c,i,row[0])==0:c.execute("UPDATE ht_invoices SET status='simulated_reconciled' WHERE id=?",(i,))
  ht_coverage.audit(c,actor,ident,'allocation:'+kind);c.commit();return h.reply(201,{'id':ident})
