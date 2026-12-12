"""Synthetic coverage preferences; no membership identifiers or payer transactions."""
import database,portal,staff_identity,datetime,secrets
PROVIDERS=('Wellpoint','Aetna','Cigna','UnitedHealthcare','CareFirst BlueCross BlueShield','Johns Hopkins Healthcare Solutions','Humana','Medicare','Medicaid','Aetna Better Health','CareFirst Community Health Plan Maryland','JAI Medical Systems','Kaiser Permanente — Medicaid only','Maryland Physicians Care','MedStar Family Choice','Priority Partners','UnitedHealthcare Community Plan')
def init(c):
 c.executescript('CREATE TABLE IF NOT EXISTS ht_coverage(owner TEXT PRIMARY KEY, provider TEXT NOT NULL, status TEXT NOT NULL); CREATE TABLE IF NOT EXISTS ht_coverage_audit(id TEXT PRIMARY KEY, actor TEXT NOT NULL, subject TEXT NOT NULL, action TEXT NOT NULL, created TEXT NOT NULL);')
 import pricing
 pricing.init(c)
def audit(c,actor,subject,action):
 c.execute('INSERT INTO ht_coverage_audit VALUES(?,?,?,?,?)',(secrets.token_hex(16),actor,subject,action,datetime.datetime.now(datetime.timezone.utc).isoformat()))
def handle(h,d,db):
 action=h.path.rsplit('/',1)[-1]; staff='/staff/' in h.path
 with database.connect(db) as c:
  c.execute('BEGIN IMMEDIATE')
  if staff:
   if not h.authorized():return h.reply(401,{'error':'Sign in required'})
   who=staff_identity.principal(c,h.token()); actor=who[0] if who else 'local-administrator'
   if action=='list':return h.reply(200,{'records':[list(r) for r in c.execute('SELECT owner,provider,status FROM ht_coverage ORDER BY owner LIMIT 500')]})
   if action=='audit':return h.reply(200,{'records':[list(r) for r in c.execute('SELECT actor,subject,action,created FROM ht_coverage_audit ORDER BY created DESC LIMIT 500')]})
   owner=d.get('owner'); status=d.get('status')
   if action!='review' or not isinstance(owner,str) or status not in ('reviewed','needs_followup'):return h.reply(400,{'error':'Invalid review'})
   if not c.execute("UPDATE ht_coverage SET status=? WHERE owner=? AND provider<>'Self-pay'",(status,owner)).rowcount:return h.reply(404,{'error':'Coverage not found'})
   audit(c,actor,owner,status);c.commit();return h.reply(200,{'ok':True})
  who=portal.customer(h,c)
  if not who:return h.reply(401,{'error':'Sign in required'})
  owner=who[0]
  if action=='me':
   row=c.execute('SELECT provider,status FROM ht_coverage WHERE owner=?',(owner,)).fetchone();return h.reply(200,{'coverage':list(row) if row else None,'providers':list(PROVIDERS)})
  provider=d.get('provider')
  if action!='save' or provider not in (*PROVIDERS,'Self-pay'):return h.reply(400,{'error':'Invalid provider'})
  status='self_pay' if provider=='Self-pay' else 'pending_review'
  c.execute('INSERT INTO ht_coverage VALUES(?,?,?) ON CONFLICT(owner) DO UPDATE SET provider=excluded.provider,status=excluded.status',(owner,provider,status));
  c.execute('DELETE FROM ht_authorizations WHERE owner=?',(owner,))
  audit(c,owner,owner,'preference_changed');c.commit();return h.reply(200,{'ok':True})
