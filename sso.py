"""Local-only staff federation; opaque single-use codes, no clinical privileges."""
import os,time,secrets,accounts,staff_identity

def enabled():
 return os.getenv('HT_ENABLE_SSO')=='1' and os.getenv('HT_REQUIRE_MFA')=='1' and os.getenv('HT_NAMED_STAFF')=='1' and os.getenv('HT_DB')!='postgresql'
def init(c):
 c.executescript('CREATE TABLE IF NOT EXISTS sso_links(email TEXT PRIMARY KEY, tenant TEXT NOT NULL, uid TEXT NOT NULL UNIQUE); CREATE TABLE IF NOT EXISTS sso_codes(code TEXT PRIMARY KEY, session TEXT NOT NULL, expires INTEGER NOT NULL); CREATE TABLE IF NOT EXISTS sso_mfa_sessions(session TEXT PRIMARY KEY);')
def issue(c,token):
 if not enabled():return None
 who=staff_identity.principal(c,token); digest=accounts.digest(token)
 if not who or staff_identity.role(c,who[0]) not in ('administrator','manager'):return None
 if not c.execute('SELECT 1 FROM sso_links WHERE email=?',(who[0],)).fetchone() or not c.execute('SELECT 1 FROM sso_mfa_sessions WHERE session=?',(digest,)).fetchone():return None
 code=secrets.token_urlsafe(32);c.execute('DELETE FROM sso_codes WHERE expires<=? OR session=?',(int(time.time()),digest));c.execute('INSERT INTO sso_codes VALUES(?,?,?)',(accounts.digest(code),digest,int(time.time())+60));return code
if __name__=='__main__':
 import argparse,server,database
 p=argparse.ArgumentParser();p.add_argument('action',choices=['link','unlink']);p.add_argument('email');p.add_argument('tenant',nargs='?');p.add_argument('uid',nargs='?');a=p.parse_args();server.init()
 with database.connect(server.DB) as c:
  email=a.email.lower();c.execute('DELETE FROM sso_links WHERE email=?',(email,));c.execute('DELETE FROM staff_sessions WHERE email=?',(email,))
  if a.action=='link':
   if not a.tenant or not a.uid or staff_identity.role(c,email) not in ('administrator','manager'):raise ValueError('Explicit eligible staff and clinical IDs required')
   c.execute('INSERT INTO sso_links VALUES(?,?,?)',(email,a.tenant,a.uid))
  staff_identity.audit(c,email,'sso_'+a.action)
