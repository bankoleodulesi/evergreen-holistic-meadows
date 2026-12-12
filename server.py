import insurance_finance
import provider_directory, insurance_documents, insurance_authorizations
import database, sso, security, ht_coverage, pricing, claims
import staff_identity, enterprise, rbac
import accounts, portal, scheduling, admissions, notifications, billing
import os,json,sqlite3,secrets,hmac,time,datetime,re,threading,argparse
from zoneinfo import ZoneInfo
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DB=os.environ.get('HT_DB',str(ROOT/'requests.db'))
NAMED=os.environ.get("HT_NAMED_STAFF")=="1" or DB=="postgresql"
PASSWORD=os.environ.get('HT_ADMIN_PASSWORD','')
SERVICES=['Senior living & admissions','Clinical & medical care','Nursing & elderly care','Medication & pharmacy','Rehabilitation & memory care','Nutrition & wellness','Counselling & family support','Safety & safeguarding','Professional partnerships'] + ['24/7 compassionate support', 'Personal care assistance', 'Medication reminders', 'Nutritious meals and snacks', 'Housekeeping and laundry', 'Social and enrichment activities', 'Comfortable home-like environment']
sessions={}; attempts={}; lock=threading.Lock()
def init():
 with database.connect(DB) as c:c.execute('CREATE TABLE IF NOT EXISTS requests(id TEXT PRIMARY KEY,name TEXT,email TEXT,phone TEXT,service TEXT,date TEXT,time TEXT,format TEXT,status TEXT)')
 with database.connect(DB) as c:accounts.init(c);scheduling.init(c);admissions.init(c);c.execute("CREATE TABLE IF NOT EXISTS request_owners(id TEXT PRIMARY KEY,email TEXT NOT NULL)")
 with database.connect(DB) as c:notifications.init(c)
 with database.connect(DB) as c:billing.init(c);staff_identity.init(c);sso.init(c);ht_coverage.init(c);pricing.init(c);claims.init(c)
 with database.connect(DB) as c:provider_directory.init(c);insurance_documents.init(c);insurance_authorizations.init(c)
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(ROOT/'public'),**kw)
 def setup(self):
  self.request.settimeout(15)
  super().setup()
 def log_message(self,fmt,*args):
  # Do not log URLs, query strings, headers or request bodies.
  pass
 def list_directory(self,path):
  self.send_error(403);return None
 def end_headers(self):
  self.send_header("Permissions-Policy","camera=(), microphone=(), geolocation=()")
  if security.hardened():self.send_header("Strict-Transport-Security","max-age=31536000")
  self.send_header("Cache-Control","no-store")
  self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY');self.send_header('Referrer-Policy','no-referrer');self.send_header('Content-Security-Policy',"default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'");super().end_headers()
 def reply(self,code,data,cookie=None):
  b=json.dumps(data).encode();self.send_response(code);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b))); 
  if cookie:self.send_header('Set-Cookie',security.cookie(cookie))
  self.end_headers();self.wfile.write(b)
 def token(self):
  from http.cookies import SimpleCookie
  try:return SimpleCookie(self.headers.get('Cookie',''))['ht_session'].value
  except (KeyError,ValueError):return ''
 def authorized(self):
  if NAMED:
   with database.connect(DB) as c:return bool(staff_identity.principal(c,self.token()))
  with lock:return sessions.get(self.token(),0)>time.time()
 def staff_guard(self):
  if not NAMED:return True
  with database.connect(DB) as c:
   who=staff_identity.principal(c,self.token())
   if not who:self.reply(401,{'error':'Sign in required'});return False
   if not rbac.allowed(staff_identity.role(c,who[0]),self.path,self.command):self.reply(403,{'error':'Permission denied'});return False
  return True
 def do_GET(self):
  if self.path=='/api/providers':
   with database.connect(DB) as c:return self.reply(200,provider_directory.listing(c,True))
  if self.path=='/api/staff/me':
   if not NAMED:
    if not self.authorized():return self.reply(401,{'error':'Sign in required'})
    return self.reply(200,{'role':'administrator','permissions':sorted(rbac.ROLES['administrator'])})
   with database.connect(DB) as c:
    who=staff_identity.principal(c,self.token())
    if not who:return self.reply(401,{'error':'Sign in required'})
    role=staff_identity.role(c,who[0]);return self.reply(200,{'role':role,'permissions':sorted(rbac.ROLES.get(role,set()))})
  if self.path.startswith('/api/admin/') and not self.staff_guard():return
  if self.path==insurance_finance.PATH:
   if not self.authorized():return self.reply(401,{'error':'Sign in required'})
   with database.connect(DB) as c:
    c.execute('BEGIN IMMEDIATE');return self.reply(200,insurance_finance.report(c))
  if self.path==insurance_authorizations.PATH:
   if not self.authorized():return self.reply(401,{'error':'Sign in required'})
   with database.connect(DB) as c:return self.reply(200,insurance_authorizations.listing(c))
  if self.path==insurance_documents.PATH:
   if not self.authorized():return self.reply(401,{'error':'Sign in required'})
   with database.connect(DB) as c:return self.reply(200,insurance_documents.listing(c))
  if self.path=='/api/admin/providers':
   if not self.authorized():return self.reply(401,{'error':'Sign in required'})
   with database.connect(DB) as c:return self.reply(200,provider_directory.listing(c))
  if self.path=='/api/admin/unified':
   if not self.authorized():return self.reply(401,{'error':'Sign in required'})
   role='administrator'
   if NAMED:
    with database.connect(DB) as c:
     who=staff_identity.principal(c,self.token())
     if not who:return self.reply(401,{'error':'Sign in required'})
     role=staff_identity.role(c,who[0])
   permissions=rbac.ROLES.get(role,set())
   if 'overview' not in permissions:return self.reply(403,{'error':'Permission denied'})
   return self.reply(200,enterprise.unified(DB,permissions))
  if self.path=='/api/admin/overview':
   if not self.authorized():return self.reply(401,{'error':'Sign in required'})
   data=enterprise.snapshot(DB)
   if NAMED:
    with database.connect(DB) as c:
     who=staff_identity.principal(c,self.token())
     if not who:return self.reply(401,{'error':'Sign in required'})
     if 'billing' not in rbac.ROLES.get(staff_identity.role(c,who[0]),set()):
      data.pop('simulated_payment_cents',None);data.pop('invoices',None)
   return self.reply(200,data)
  if self.path=='/api/admin/requests':
   if not self.authorized():return self.reply(401,{'error':'Sign in required'})
   with database.connect(DB) as c:
    c.row_factory=database.Row;return self.reply(200,[dict(r) for r in c.execute('SELECT * FROM requests ORDER BY rowid DESC LIMIT 500')])
  if self.path.startswith('/api/'):return self.reply(404,{'error':'Not found'})
  return super().do_GET()
 def do_POST(self):
  if not security.origin_allowed(self.headers):return self.reply(403,{'error':'Origin rejected'})
  try:
   n=int(self.headers.get('Content-Length','0'))
   if not 0<n<=(2800000 if self.path==insurance_documents.PATH else 8192) or self.headers.get_content_type()!='application/json' or self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length',[]))!=1:raise ValueError('Invalid framing')
   d=json.loads(self.rfile.read(n))
   if not isinstance(d,dict):raise ValueError('Invalid JSON object')
  except (ValueError,AssertionError):return self.reply(400,{'error':'Invalid request'})
  if (self.path.startswith(('/api/admin/','/api/billing/staff/','/api/admissions/staff/','/api/notifications/','/api/coverage/staff/','/api/pricing/staff/','/api/claims/staff/')) or self.path=='/api/schedule/manage') and not self.staff_guard():return
  if self.path==insurance_authorizations.PATH:
   if not self.authorized():return self.reply(401,{'error':'Sign in required'})
   try:
    with database.connect(DB) as c:
     actor=str(staff_identity.principal(c,self.token())[0]) if NAMED else 'local administrator'
     ident=insurance_authorizations.save(c,d,actor)
   except ValueError as e:return self.reply(400,{'error':str(e)})
   return self.reply(200,{'id':ident})
  if self.path==insurance_documents.PATH:
   if not self.authorized():return self.reply(401,{'error':'Sign in required'})
   try:
    with database.connect(DB) as c:
     actor=str(staff_identity.principal(c,self.token())[0]) if NAMED else 'local administrator'
     action=d.get('action')
     if action=='upload':ident=insurance_documents.upload(c,d,actor)
     elif action=='review':ident=insurance_documents.review(c,d,actor)
     elif action=='download':
      if not isinstance(d.get('id'),str):raise ValueError('Invalid ID')
      row=c.execute('SELECT payload FROM insurance_documents WHERE id=?',(d['id'],)).fetchone()
      if not row:raise ValueError('Unknown document')
      insurance_documents.audit(c,d['id'],actor,'downloaded');return self.reply(200,{'payload':row[0]})
     else:raise ValueError('Unknown action')
   except ValueError as e:return self.reply(400,{'error':str(e)})
   return self.reply(200,{'id':ident})
  if self.path=='/api/admin/providers':
   if not self.authorized():return self.reply(401,{'error':'Sign in required'})
   try:
    with database.connect(DB) as c:
     actor=staff_identity.principal(c,self.token())[0] if NAMED else 'local administrator'
     ident=provider_directory.save(c,d,str(actor))
   except (ValueError, *database.IntegrityError) as e:return self.reply(400,{'error':str(e) if isinstance(e,ValueError) else 'Duplicate provider'})
   return self.reply(200,{'id':ident})
  if self.path.startswith("/api/claims/staff/"):return claims.handle(self,d,DB)
  if self.path in ("/api/pricing/rates","/api/pricing/staff/set","/api/pricing/staff/authorize","/api/pricing/staff/list"):return pricing.handle(self,d,DB)
  if self.path.startswith("/api/coverage/"):return ht_coverage.handle(self,d,DB)
  if self.path.startswith("/api/billing/"):return billing.handle(self,d,DB)
  if self.path.startswith("/api/notifications/"):return notifications.handle(self,d,DB)
  if self.path.startswith("/api/admissions/"):return admissions.handle(self,d,DB)
  if self.path in ('/api/schedule/availability','/api/schedule/manage'):return scheduling.handle(self,d,DB)
  if self.path.startswith('/api/family/'):return portal.handle(self,d,DB)
  if self.path.startswith('/api/customer/'):return accounts.handle(self,d,DB)
  if self.path=='/api/sso/issue':
   with database.connect(DB) as c:code=sso.issue(c,self.token())
   return self.reply(200,{'code':code}) if code else self.reply(403,{'error':'SSO unavailable or not authorised'})
  if self.path=='/api/login':
   with lock:
    now=time.time();ip=self.client_address[0];recent=[x for x in attempts.get(ip,[]) if now-x<60];attempts[ip]=recent
    if len(recent)>=8:return self.reply(429,{'error':'Try again later'})
    recent.append(now)
    p=d.get('password');
    if NAMED:
     with database.connect(DB) as c:
      token=staff_identity.login(c,d.get('email'),p,d.get('otp'))
      if token and sso.enabled():c.execute('INSERT INTO sso_mfa_sessions VALUES(?)',(accounts.digest(token),))
     if not token:return self.reply(401,{'error':'Invalid credentials'})
     return self.reply(200,{'ok':True},'ht_session='+token+'; HttpOnly; SameSite=Strict; Path=/; Max-Age=3600')
    if not isinstance(p,str) or not PASSWORD or not hmac.compare_digest(p.encode(),PASSWORD.encode()):return self.reply(401,{'error':'Invalid credentials'})
    token=secrets.token_urlsafe(32);sessions[token]=now+3600
   return self.reply(200,{'ok':True},'ht_session='+token+'; HttpOnly; SameSite=Strict; Path=/; Max-Age=3600')
  if self.path=='/api/logout':
   if NAMED:
    with database.connect(DB) as c:staff_identity.logout(c,self.token())
   with lock:sessions.pop(self.token(),None)
   return self.reply(200,{'ok':True},'ht_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0')
  if self.path=='/api/requests':
   try:
    keys=['name','email','phone','service','date','time','format'];v=[d[k].strip() for k in keys];assert all(v);assert len(v[0])<=120 and len(v[1])<=254 and len(v[2])<=40;assert re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',v[1]);assert re.fullmatch(r'[+0-9 ()-]{7,40}',v[2]);assert v[3] in SERVICES and v[6] in ['Phone call','Virtual consultation','Facility tour'];assert datetime.date.fromisoformat(v[4])>=datetime.datetime.now(ZoneInfo('America/New_York')).date();assert re.fullmatch(r'\d{2}:\d{2}',v[5]);datetime.time.fromisoformat(v[5]);assert d.get('consent') is True
   except (KeyError,AttributeError,ValueError,AssertionError):return self.reply(400,{'error':'Check required fields, date and consent.'})
   ident=secrets.token_hex(8)
   with database.connect(DB) as c:
    c.execute('INSERT INTO requests VALUES(?,?,?,?,?,?,?,?,?)',(ident,*v,'pending'))
    if d.get("sms_optin") is True:c.execute("INSERT INTO sms_optin VALUES(?)",(ident,))
    who=portal.customer(self,c)
    if who:c.execute('INSERT INTO request_owners VALUES(?,?)',(ident,who[0]))
   return self.reply(201,{'id':ident})
  if self.path=='/api/admin/status':
   if not self.authorized():return self.reply(401,{'error':'Sign in required'})
   if d.get('status') not in ['pending','contacted','closed'] or not isinstance(d.get('id'),str):return self.reply(400,{'error':'Invalid status'})
   with database.connect(DB) as c:
    c.execute('BEGIN IMMEDIATE')
    if c.execute('SELECT 1 FROM appointments WHERE request_id=?',(d['id'],)).fetchone():return self.reply(409,{'error':'Cancel appointment before changing enquiry status'})
    count=c.execute('UPDATE requests SET status=? WHERE id=?',(d['status'],d['id'])).rowcount
   return self.reply(200 if count else 404,{'ok':bool(count)})
  return self.reply(404,{'error':'Not found'})
if __name__=='__main__':
 security.validate(NAMED)
 if not __debug__:raise SystemExit('Optimized Python is not supported')
 if os.getenv('HT_REQUIRE_MFA')=='1':
  if not NAMED:raise SystemExit('MFA requires named staff mode')
  staff_identity.staff_mfa.cipher()
  init()
  with database.connect(DB) as c:c.execute('DELETE FROM staff_sessions')
 if not NAMED and len(PASSWORD)<12:raise SystemExit('Set HT_ADMIN_PASSWORD to a unique password of at least 12 characters.')
 p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=int(os.getenv('PORT','8080')));a=p.parse_args();init();host=os.getenv('HOST','127.0.0.1');print(f'http://{host}:{a.port}',flush=True);ThreadingHTTPServer((host,a.port),Handler).serve_forever()
 
