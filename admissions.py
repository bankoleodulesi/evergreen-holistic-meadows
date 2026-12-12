import database
"""Nonclinical admission requests; approval is not clinical admission."""
import sqlite3,secrets,datetime
import portal
TRANSITIONS={'submitted':['review','withdrawn'],'review':['approved','declined','withdrawn'],'approved':[],'declined':[],'withdrawn':[]}
def init(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS admissions(id TEXT PRIMARY KEY,owner TEXT NOT NULL,care TEXT NOT NULL,preferred_date TEXT NOT NULL,status TEXT NOT NULL); CREATE TABLE IF NOT EXISTS onboarding_tasks(admission_id TEXT NOT NULL,task TEXT NOT NULL,done INTEGER NOT NULL,PRIMARY KEY(admission_id,task)); CREATE TABLE IF NOT EXISTS admission_events(id TEXT NOT NULL,status TEXT NOT NULL,actor TEXT NOT NULL,at TEXT NOT NULL);''')
TASKS=('orientation','payment_review','room_readiness','welcome_pack')
def handle(h,d,db):
 with database.connect(db) as c:
  c.row_factory=database.Row;c.execute('BEGIN IMMEDIATE')
  staff=h.path.startswith('/api/admissions/staff/');who=None if staff else portal.customer(h,c)
  if not (h.authorized() if staff else who):return h.reply(401,{'error':'Sign in required'})
  actor='staff' if staff else who[0];action=h.path.rsplit('/',1)[-1]
  if action in ('onboarding','task'):
   ident=d.get('id')
   if not isinstance(ident,str):return h.reply(400,{'error':'Invalid reference'})
   row=c.execute('SELECT * FROM admissions WHERE id=?',(ident,)).fetchone()
   if not row or (not staff and row['owner']!=actor):return h.reply(404,{'error':'Not found'})
   if row['status']!='approved':return h.reply(409,{'error':'Preliminary approval required'})
   if action=='task':
    if not staff:return h.reply(403,{'error':'Staff only'})
    task=d.get('task');done=d.get('done')
    if task not in TASKS or type(done) is not bool:return h.reply(400,{'error':'Invalid task'})
    c.execute('INSERT INTO onboarding_tasks VALUES(?,?,?) ON CONFLICT(admission_id,task) DO UPDATE SET done=excluded.done',(ident,task,int(done)))
    c.execute('INSERT INTO admission_events VALUES(?,?,?,?)',(ident,'onboarding:'+task+':'+str(done),actor,datetime.datetime.now(datetime.timezone.utc).isoformat()))
   states=dict((r[0],bool(r[1])) for r in c.execute('SELECT task,done FROM onboarding_tasks WHERE admission_id=?',(ident,)))
   c.commit()
   return h.reply(200,{'tasks':[{'task':t,'done':states.get(t,False)} for t in TASKS]})
  if action=='list':
   rows=c.execute('SELECT * FROM admissions ORDER BY rowid DESC LIMIT 500') if staff else c.execute('SELECT * FROM admissions WHERE owner=? ORDER BY rowid DESC LIMIT 500',(actor,))
   return h.reply(200,{'applications':[dict(r) for r in rows]})
  if action=='submit' and not staff:
   care=d.get('care');date=d.get('preferred_date')
   try:valid=isinstance(date,str) and datetime.date.fromisoformat(date)>=datetime.date.today()
   except ValueError:valid=False
   if care not in ('Residential care','Respite care','Assisted living') or not valid or d.get('consent') is not True:return h.reply(400,{'error':'Check care type, date and consent'})
   ident=secrets.token_hex(16);status='submitted';c.execute('INSERT INTO admissions VALUES(?,?,?,?,?)',(ident,actor,care,date,status))
  elif action=='update':
   ident=d.get('id');status=d.get('status')
   if not isinstance(ident,str) or not isinstance(status,str):return h.reply(400,{'error':'Invalid fields'})
   row=c.execute('SELECT * FROM admissions WHERE id=?',(ident,)).fetchone()
   if not row or (not staff and row['owner']!=actor):return h.reply(404,{'error':'Not found'})
   if status not in TRANSITIONS[row['status']] or (not staff and status!='withdrawn') or (staff and status=='withdrawn'):return h.reply(409,{'error':'Invalid transition'})
   c.execute('UPDATE admissions SET status=? WHERE id=?',(status,ident))
  else:return h.reply(404,{'error':'Not found'})
  c.execute('INSERT INTO admission_events VALUES(?,?,?,?)',(ident,status,actor,datetime.datetime.now(datetime.timezone.utc).isoformat()));c.commit()
  return h.reply(201 if action=='submit' else 200,{'id':ident,'status':status})
