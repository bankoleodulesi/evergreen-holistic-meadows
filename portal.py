import database
"""Evaluation-only bridge to the existing SG-SLCMS portal, never to clinical APIs."""
import json, http.client, sqlite3, time, secrets
from http.cookies import SimpleCookie
import accounts

def customer(h,c):
 try: token=SimpleCookie(h.headers.get('Cookie',''))['ht_customer'].value
 except (KeyError,ValueError): return None
 return c.execute('SELECT email FROM customer_sessions WHERE token=? AND expires>?',(accounts.digest(token),int(time.time()))).fetchone()

def upstream(method,path,data=None,sid=None):
 conn=http.client.HTTPConnection('127.0.0.1',8081,timeout=5)
 try:
  headers={'Content-Type':'application/json'}
  if sid: headers['Cookie']='sid='+sid
  conn.request(method,path,None if data is None else json.dumps(data),headers)
  r=conn.getresponse(); raw=r.read(1048577)
  if len(raw)>1048576: raise ValueError('Response too large')
  return r.status,json.loads(raw),r.getheader('Set-Cookie','')
 finally: conn.close()

def handle(h,d,db):
 with database.connect(db) as c:
  who=customer(h,c)
  if not who:return h.reply(401,{'error':'Website sign-in required'})
  if h.path=='/api/family/requests':
   return h.reply(200,{'requests':[dict(zip(('id','service','date','time','status'),r)) for r in c.execute('SELECT r.id,r.service,r.date,r.time,r.status FROM requests r JOIN request_owners o ON o.id=r.id WHERE o.email=? ORDER BY r.rowid DESC LIMIT 200',(who[0],))]})
 if h.path!='/api/family/read':return h.reply(404,{'error':'Not found'})
 pw=d.get('password'); email=d.get('email'); otp=d.get('otp','')
 if not isinstance(email,str) or not isinstance(pw,str) or not isinstance(otp,str) or len(email)>254 or not 12<=len(pw)<=256 or len(otp)>16:return h.reply(400,{'error':'Invalid portal credentials'})
 sid=None
 try:
  status,_,cookie=upstream('POST','/api/login',{'email':email,'password':pw,'otp':otp})
  if status!=200:return h.reply(403,{'error':'Care portal sign-in denied'})
  sid=SimpleCookie(cookie)['sid'].value
  status,home,_=upstream('GET','/api/portal-home',sid=sid)
  if status!=200:return h.reply(403,{'error':'Authorised resident or family account required'})
  status,entries,_=upstream('POST','/api/portal-read',{},sid)
  if status!=200:return h.reply(403,{'error':'Care portal access denied'})
  return h.reply(200,{'resident':home['resident'],'kind':home['kind'],'entries':[{'kind':x['kind'],'body':x['body'],'created':x['created']} for x in entries['entries']]})
 except (OSError,ValueError,KeyError,http.client.HTTPException):return h.reply(503,{'error':'Care portal unavailable'})
 finally:
  if sid:
   try:upstream('POST','/api/logout',{},sid)
   except (OSError,ValueError,http.client.HTTPException):pass
