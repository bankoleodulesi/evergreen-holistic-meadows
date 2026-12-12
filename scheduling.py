import database
"""Evaluation scheduler: one shared appointment resource, 30-minute slots."""
import datetime as dt, sqlite3
from zoneinfo import ZoneInfo
ZONE=ZoneInfo('America/New_York')
def init(c):
 c.execute('CREATE TABLE IF NOT EXISTS appointments(request_id TEXT PRIMARY KEY, day TEXT NOT NULL, slot TEXT NOT NULL, UNIQUE(day,slot))')
def valid(day,slot):
 try:
  date=dt.date.fromisoformat(day); t=dt.time.fromisoformat(slot)
  return date.isoformat()==day and slot in slots() and date.weekday()<5 and dt.datetime.combine(date,t,ZONE)>dt.datetime.now(ZONE)
 except (ValueError,TypeError):return False
def slots():return [f'{h:02}:{m:02}' for h in range(9,17) for m in (0,30)]
def handle(h,d,db):
 if h.path=='/api/schedule/availability':
  day=d.get('date')
  with database.connect(db) as c:
   used={r[0] for r in c.execute('SELECT slot FROM appointments WHERE day=?',(day,))} if isinstance(day,str) else set()
  return h.reply(200,{'slots':[s for s in slots() if valid(day,s) and s not in used],'timezone':'America/New_York'})
 if not h.authorized():return h.reply(401,{'error':'Sign in required'})
 ident=d.get('id'); action=d.get('action'); day=d.get('date'); slot=d.get('time')
 if not isinstance(ident,str) or action not in ('confirm','cancel'):return h.reply(400,{'error':'Invalid action'})
 if action=='confirm' and not valid(day,slot):return h.reply(400,{'error':'Choose a future weekday slot, 9am–5pm Eastern'})
 try:
  with database.connect(db) as c:
   c.execute('BEGIN IMMEDIATE')
   if not c.execute('SELECT 1 FROM requests WHERE id=?',(ident,)).fetchone():return h.reply(404,{'error':'Request not found'})
   if action=='confirm':
    c.execute('INSERT INTO appointments VALUES(?,?,?) ON CONFLICT(request_id) DO UPDATE SET day=excluded.day,slot=excluded.slot',(ident,day,slot))
    c.execute("UPDATE requests SET status='confirmed',date=?,time=? WHERE id=?",(day,slot,ident))
   else:
    c.execute('DELETE FROM appointments WHERE request_id=?',(ident,));c.execute("UPDATE requests SET status='cancelled' WHERE id=?",(ident,))
 except database.IntegrityError:return h.reply(409,{'error':'Slot already reserved'})
 return h.reply(200,{'ok':True})
