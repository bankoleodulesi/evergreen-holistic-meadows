"""Named staff identities; local staging only. Explicit role assignments."""
import os, staff_mfa, rbac, accounts, database, secrets, time, hmac, re, getpass

def init(c):
 c.executescript('CREATE TABLE IF NOT EXISTS staff_users(email TEXT PRIMARY KEY,salt TEXT NOT NULL,hash TEXT NOT NULL,active INTEGER NOT NULL); CREATE TABLE IF NOT EXISTS staff_sessions(token TEXT PRIMARY KEY,email TEXT NOT NULL,expires INTEGER NOT NULL); CREATE TABLE IF NOT EXISTS staff_audit(id TEXT PRIMARY KEY,email TEXT NOT NULL,event TEXT NOT NULL,created INTEGER NOT NULL);')
 staff_mfa.init(c)
 c.execute('CREATE TABLE IF NOT EXISTS staff_roles(email TEXT PRIMARY KEY,role TEXT NOT NULL)')
def audit(c,email,event):
 c.execute('INSERT INTO staff_audit VALUES(?,?,?,?)',(secrets.token_hex(16),email,event,int(time.time())))
def valid_email(e):return isinstance(e,str) and len(e)<=254 and bool(re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',e))
def provision(c,email,p,role="administrator"):
 if role not in rbac.ROLES:raise ValueError("Unknown role")
 if not valid_email(email) or not 12<=len(p)<=128:raise ValueError('Valid email and password of 12–128 characters required')
 salt=secrets.token_hex(16);email=email.lower();c.execute('INSERT INTO staff_users VALUES(?,?,?,1)',(email,salt,accounts.password(p,salt)));c.execute('INSERT INTO staff_roles VALUES(?,?)',(email,role));audit(c,email,'provision:'+role)
def login(c,email,p,otp=None):
 if not valid_email(email) or not isinstance(p,str) or not 12<=len(p)<=128:return None
 email=email.lower();r=c.execute('SELECT salt,hash,active FROM staff_users WHERE email=?',(email,)).fetchone();actual=accounts.password(p,r[0] if r else '00'*16)
 if not r or not hmac.compare_digest(actual,r[1]) or not r[2]:audit(c,email,'login_failed');return None
 if os.getenv("HT_REQUIRE_MFA")=="1" and not staff_mfa.verify(c,email,otp):audit(c,email,"mfa_failed");return None
 token=secrets.token_urlsafe(32);c.execute('DELETE FROM staff_sessions WHERE expires<=?',(int(time.time()),));c.execute('INSERT INTO staff_sessions VALUES(?,?,?)',(accounts.digest(token),email,int(time.time())+3600));audit(c,email,'login');return token
def principal(c,token):
 return c.execute('SELECT u.email FROM staff_sessions s JOIN staff_users u ON s.email=u.email WHERE s.token=? AND s.expires>? AND u.active=1',(accounts.digest(token),int(time.time()))).fetchone()
def role(c,email):
 r=c.execute('SELECT role FROM staff_roles WHERE email=?',(email,)).fetchone()
 return r[0] if r else None
def assign(c,email,new_role):
 email=email.lower()
 if new_role not in rbac.ROLES or not c.execute('SELECT 1 FROM staff_users WHERE email=?',(email,)).fetchone():raise ValueError('Unknown role or staff account')
 c.execute('DELETE FROM staff_roles WHERE email=?',(email,));c.execute('INSERT INTO staff_roles VALUES(?,?)',(email,new_role));c.execute('DELETE FROM staff_sessions WHERE email=?',(email,));audit(c,email,'role:'+new_role)
def logout(c,token):
 r=principal(c,token);c.execute('DELETE FROM staff_sessions WHERE token=?',(accounts.digest(token),));
 if r:audit(c,r[0],'logout')
def disable(c,email):
 c.execute('UPDATE staff_users SET active=0 WHERE email=?',(email.lower(),));c.execute('DELETE FROM staff_sessions WHERE email=?',(email.lower(),));audit(c,email.lower(),'disable')
if __name__=='__main__':
 import server,argparse
 p=argparse.ArgumentParser();p.add_argument('action',choices=['create','disable','assign']);p.add_argument('email');p.add_argument('--role',choices=sorted(rbac.ROLES));a=p.parse_args();server.init()
 with database.connect(server.DB) as c:
  if a.action=='create':
   pw=getpass.getpass('Staff password: ')
   if pw!=getpass.getpass('Repeat password: '):raise SystemExit('Passwords differ')
   provision(c,a.email,pw,a.role or "administrator")
  elif a.action=="assign":
   if not a.role:raise SystemExit("--role required")
   assign(c,a.email,a.role)
  else:disable(c,a.email)
 print('Staff operation completed')
