import database
"""Transactional outbox; dry-run by default, no clinical content."""
import sqlite3, os, smtplib, ssl, json, urllib.request, urllib.parse, base64, time
from email.message import EmailMessage

def init(c):
 if getattr(c,"postgres",False):
  from pg_notifications import init
  return init(c)
 c.execute('CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY, channel TEXT, recipient TEXT, event TEXT, status TEXT DEFAULT "pending", attempts INTEGER DEFAULT 0, created INTEGER DEFAULT (unixepoch()))')
 for table,recipient,event,condition in [('requests','NEW.email','appointment','OLD.status != NEW.status OR OLD.date != NEW.date OR OLD.time != NEW.time'),('admissions','NEW.owner','admission','OLD.status != NEW.status')]:
  for operation in ('INSERT','UPDATE'):
   when=' WHEN '+condition if operation=='UPDATE' else ''
   c.execute(f'''CREATE TRIGGER IF NOT EXISTS notify_{table}_{operation} AFTER {operation} ON {table}{when} BEGIN INSERT INTO notifications(channel,recipient,event) VALUES('email',{recipient},'{event}'); END''')
 # SMS requires explicit opt-in, not merely a supplied phone number.
 c.execute('CREATE TABLE IF NOT EXISTS sms_optin(request_id TEXT PRIMARY KEY)')
 c.execute('''CREATE TRIGGER IF NOT EXISTS notify_sms AFTER UPDATE ON requests WHEN (OLD.status != NEW.status OR OLD.date != NEW.date OR OLD.time != NEW.time) AND EXISTS(SELECT 1 FROM sms_optin WHERE request_id=NEW.id) BEGIN INSERT INTO notifications(channel,recipient,event) VALUES('sms',NEW.phone,'appointment'); END''')

def deliver(channel,recipient):
 if os.environ.get('HT_NOTIFICATION_MODE')!='live':return 'simulated'
 body='Evergreen Holistic Meadows: You have a service update. Please sign in to your account or contact +1 301-257-1084. No reply required.'
 if channel=='email':
  m=EmailMessage();m['From']=os.environ['HT_SMTP_FROM'];m['To']=recipient;m['Subject']='Evergreen Holistic Meadows service update';m.set_content(body)
  with smtplib.SMTP_SSL(os.environ['HT_SMTP_HOST'],int(os.environ.get('HT_SMTP_PORT','465')),timeout=15,context=ssl.create_default_context()) as s:
   s.login(os.environ['HT_SMTP_USER'],os.environ['HT_SMTP_PASSWORD']);s.send_message(m)
 else:
  sid=os.environ['HT_TWILIO_SID'];token=os.environ['HT_TWILIO_TOKEN'];data=urllib.parse.urlencode({'To':recipient,'From':os.environ['HT_TWILIO_FROM'],'Body':body}).encode();req=urllib.request.Request('https://api.twilio.com/2010-04-01/Accounts/'+urllib.parse.quote(sid,safe='')+'/Messages.json',data=data,headers={'Authorization':'Basic '+base64.b64encode((sid+':'+token).encode()).decode()})
  with urllib.request.urlopen(req,timeout=15) as r:r.read()
 return 'accepted'

def process(db,send=deliver):
 with database.connect(db) as c:
  c.execute('BEGIN IMMEDIATE');row=c.execute("SELECT id,channel,recipient FROM notifications WHERE status='pending' ORDER BY id LIMIT 1").fetchone()
  if not row:return False
  c.execute("UPDATE notifications SET status='processing',attempts=attempts+1 WHERE id=?",(row[0],))
 try:status=send(row[1],row[2])
 except Exception:status='failed'
 with database.connect(db) as c:c.execute('UPDATE notifications SET status=? WHERE id=?',(status,row[0]))
 return True

def handle(h,d,db):
 if not h.authorized():return h.reply(401,{'error':'Sign in required'})
 with database.connect(db) as c:
  if h.path=='/api/notifications/list':return h.reply(200,{'items':[dict(zip(('id','channel','event','status','attempts'),r)) for r in c.execute('SELECT id,channel,event,status,attempts FROM notifications ORDER BY id DESC LIMIT 500')]})
  if h.path=='/api/notifications/retry' and type(d.get('id')) is int:
   n=c.execute("UPDATE notifications SET status='pending' WHERE id=? AND status='failed' AND attempts<3",(d['id'],)).rowcount;return h.reply(200 if n else 409,{'ok':bool(n)})
 return h.reply(404,{'error':'Not found'})

if __name__=='__main__':
 import server
 server.init()
 while True:
  if not process(server.DB):time.sleep(2)
