import unittest,tempfile,os,threading,urllib.request,urllib.error,json,time
from unittest.mock import patch
import server
class OverviewAccess(unittest.TestCase):
 def test_logout_and_expiry(self):
  with tempfile.TemporaryDirectory() as d, patch.multiple(server,DB=os.path.join(d,'test.db'),NAMED=False):
   server.init();srv=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);t=threading.Thread(target=srv.serve_forever);t.start()
   base=f'http://127.0.0.1:{srv.server_port}'
   def request(path,token='',post=False):
    req=urllib.request.Request(base+path,data=b'{}' if post else None,headers={'Cookie':'ht_session='+token,'Content-Type':'application/json'})
    try:return urllib.request.urlopen(req)
    except urllib.error.HTTPError as e:return e
   try:
    with request('/api/admin/overview') as r:self.assertEqual(r.status,401)
    server.sessions['test-valid']=time.time()+60
    with request('/api/admin/overview','test-valid') as r:
     self.assertEqual(r.status,200);self.assertEqual(r.headers['Cache-Control'],'no-store');self.assertIn('appointments',json.load(r))
    with request('/api/logout','test-valid',True) as r:self.assertEqual(r.status,200)
    with request('/api/admin/overview','test-valid') as r:self.assertEqual(r.status,401)
    server.sessions['test-expired']=time.time()-1
    with request('/api/admin/overview','test-expired') as r:self.assertEqual(r.status,401)
   finally:
    server.sessions.pop('test-valid',None);server.sessions.pop('test-expired',None);srv.shutdown();t.join();srv.server_close()
