import database
import hashlib, secrets, time, re, sqlite3, hmac, threading
lock=threading.Lock(); attempts={}
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def password(p,s):return hashlib.scrypt(p.encode(),salt=bytes.fromhex(s),n=16384,r=8,p=1).hex()
def init(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS customers(email TEXT PRIMARY KEY,salt TEXT NOT NULL,hash TEXT NOT NULL,recovery TEXT NOT NULL); CREATE TABLE IF NOT EXISTS customer_sessions(token TEXT PRIMARY KEY,email TEXT NOT NULL,expires INTEGER NOT NULL);''')
def handle(h,d,db):
 path=h.path; now=int(time.time()); reply=h.reply
 with lock:
  ip=h.client_address[0]; recent=[x for x in attempts.get(ip,[]) if now-x<60]; attempts[ip]=recent
  if len(recent)>=12:return reply(429,{'error':'Try again later'})
  recent.append(now)
 e=d.get('email',''); p=d.get('password','')
 if not isinstance(e,str) or not isinstance(p,str):return reply(400,{'error':'Invalid fields'})
 e=e.strip().lower()
 if path not in ('/api/customer/me','/api/customer/logout') and (len(e)>254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',e) or not 12<=len(p)<=128):return reply(400,{'error':'Valid email and password of 12–128 characters required'})
 from http.cookies import SimpleCookie
 try: token=SimpleCookie(h.headers.get('Cookie',''))['ht_customer'].value
 except (KeyError,ValueError):token=''
 with database.connect(db) as c:
  c.execute('DELETE FROM customer_sessions WHERE expires<=?',(now,))
  if path=='/api/customer/register':
   salt=secrets.token_hex(16); code=secrets.token_urlsafe(32)
   try:c.execute('INSERT INTO customers VALUES(?,?,?,?)',(e,salt,password(p,salt),digest(code)))
   except database.IntegrityError:return reply(409,{'error':'Account unavailable'})
   c.commit();return reply(201,{'recovery_code':code})
  if path=='/api/customer/login':
   row=c.execute('SELECT salt,hash FROM customers WHERE email=?',(e,)).fetchone(); actual=password(p,row[0] if row else '00'*16)
   if not row or not hmac.compare_digest(actual,row[1]):return reply(401,{'error':'Invalid credentials'})
   c.execute('DELETE FROM customer_sessions WHERE token=?',(digest(token),));token=secrets.token_urlsafe(32);c.execute('INSERT INTO customer_sessions VALUES(?,?,?)',(digest(token),e,now+3600));c.commit();return reply(200,{'ok':True},'ht_customer='+token+'; HttpOnly; SameSite=Strict; Path=/; Max-Age=3600')
  if path=='/api/customer/recover':
   code=d.get('recovery_code');
   if not isinstance(code,str) or len(code)>128:return reply(400,{'error':'Invalid recovery code'})
   salt=secrets.token_hex(16); new=secrets.token_urlsafe(32)
   if not c.execute('UPDATE customers SET salt=?,hash=?,recovery=? WHERE email=? AND recovery=?',(salt,password(p,salt),digest(new),e,digest(code))).rowcount:return reply(401,{'error':'Invalid recovery credentials'})
   c.execute('DELETE FROM customer_sessions WHERE email=?',(e,));c.commit();return reply(200,{'recovery_code':new})
  if path=='/api/customer/logout':
   c.execute('DELETE FROM customer_sessions WHERE token=?',(digest(token),));c.commit();return reply(200,{'ok':True},'ht_customer=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0')
  if path=='/api/customer/me':
   row=c.execute('SELECT email FROM customer_sessions WHERE token=? AND expires>?',(digest(token),now)).fetchone();return reply(200,{'email':row[0]}) if row else reply(401,{'error':'Sign in required'})
 return reply(404,{'error':'Not found'})
