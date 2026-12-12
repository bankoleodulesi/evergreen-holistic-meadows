import unittest,sqlite3,tempfile,os,time,sys
from pathlib import Path
from unittest.mock import patch
import sso,staff_identity,accounts
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'slcms'))
import sso_local
class Handler:
 headers={}
 def send(self,status,data,cookie=None):return status,data,cookie
class Federation(unittest.TestCase):
 def test_exchange_replay_and_revocation(self):
  with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{'HT_ENABLE_SSO':'1','HT_REQUIRE_MFA':'1','HT_NAMED_STAFF':'1','SLCMS_SSO_HT_DB':tmp+'/website.db'}):
   with sqlite3.connect(tmp+'/website.db') as w,sqlite3.connect(':memory:') as c:
    staff_identity.init(w);sso.init(w);staff_identity.provision(w,'a@example.invalid','synthetic-password','manager');token='synthetic-session';d=accounts.digest(token);w.execute('INSERT INTO staff_sessions VALUES(?,?,?)',(d,'a@example.invalid',int(time.time())+300));w.execute('INSERT INTO sso_links VALUES(?,?,?)',('a@example.invalid','t','u'));self.assertIsNone(sso.issue(w,token));w.execute('INSERT INTO sso_mfa_sessions VALUES(?)',(d,));code=sso.issue(w,token);w.commit()
    c.executescript("CREATE TABLE users(id,tenant_id,role); INSERT INTO users VALUES('u','t','viewer'); CREATE TABLE portal_accounts(user_id); CREATE TABLE facilities(tenant_id); INSERT INTO facilities VALUES('t'),('other');")
    h=Handler();status,_,cookie=sso_local.handle(h,c,'/api/local-sso/exchange','POST',{'code':code});self.assertEqual(status,200);h.headers={'Cookie':cookie.split(';')[0]};self.assertEqual(sso_local.handle(h,c,'/api/local-sso/overview','GET',{})[1],{'facilities':1});self.assertEqual(sso_local.handle(h,c,'/api/local-sso/exchange','POST',{'code':code})[0],401);staff_identity.disable(w,'a@example.invalid');w.commit();self.assertEqual(sso_local.handle(h,c,'/api/local-sso/overview','GET',{})[0],401)
