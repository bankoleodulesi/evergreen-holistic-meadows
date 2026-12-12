import unittest,tempfile,os,threading,urllib.request,urllib.error,json,http.cookiejar
from unittest.mock import patch
import server,database,staff_identity
class Unified(unittest.TestCase):
 def test_permissions(self):
  with tempfile.TemporaryDirectory() as d,patch.multiple(server,DB=os.path.join(d,'test.db'),NAMED=True):
   server.init()
   with database.connect(server.DB) as c:
    for role in ('administrator','manager','finance'):
     staff_identity.provision(c,role+'@example.invalid','synthetic-password',role)
   srv=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);t=threading.Thread(target=srv.serve_forever);t.start()
   base=f'http://127.0.0.1:{srv.server_port}'
   def call(op,path,data=None):
    req=urllib.request.Request(base+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    try:r=op.open(req,timeout=5)
    except urllib.error.HTTPError as e:r=e
    with r:return r.status,json.load(r),r.headers.get('Cache-Control')
   try:
    self.assertEqual(call(urllib.request.build_opener(),'/api/admin/unified')[0],401)
    for role in ('administrator','manager','finance'):
     op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
     self.assertEqual(call(op,'/api/login',{'email':role+'@example.invalid','password':'synthetic-password'})[0],200)
     status,data,cache=call(op,'/api/admin/unified');self.assertEqual(cache,'no-store')
     self.assertEqual(status,403 if role=='finance' else 200)
     if status==200:
      self.assertIn('operations',data);self.assertEqual('finance' in data,role=='administrator')
     if status==200:
      self.assertEqual('insurance_operations' in data,role=='administrator')
      self.assertEqual('simulated_payment_cents' in data['operations'],role=='administrator')
      self.assertEqual('invoices' in data['operations'],role=='administrator')
      if role=='administrator':self.assertEqual(data['insurance_operations']['providers'],{'unverified':17})
      _,overview,_=call(op,'/api/admin/overview');self.assertEqual('simulated_payment_cents' in overview,role=='administrator')
     call(op,'/api/logout',{});self.assertEqual(call(op,'/api/admin/unified')[0],401)
   finally:srv.shutdown();t.join();srv.server_close()
