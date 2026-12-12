import unittest,sqlite3,staff_identity as s,rbac
class RBAC(unittest.TestCase):
 def test_matrix(self):
  routes=[('GET','/api/admin/requests','enquiries'),('POST','/api/admin/status','enquiries'),('POST','/api/schedule/manage','enquiries'),('POST','/api/admissions/staff/update','admissions'),('POST','/api/billing/staff/create','billing'),('POST','/api/notifications/retry','notifications'),('GET','/api/admin/overview','overview')]
  for role,perms in rbac.ROLES.items():
   for method,path,perm in routes:self.assertEqual(rbac.allowed(role,path,method),perm in perms)
   self.assertFalse(rbac.allowed(role,'/api/admin/unknown','GET'))
  self.assertFalse(rbac.allowed(None,'/api/admin/requests','GET'))
 def test_reassignment(self):
  with sqlite3.connect(':memory:') as c:
   s.init(c);s.provision(c,'a@example.invalid','synthetic-password','finance');t=s.login(c,'a@example.invalid','synthetic-password');self.assertEqual(s.role(c,'a@example.invalid'),'finance');s.assign(c,'a@example.invalid','reception');self.assertIsNone(s.principal(c,t));self.assertEqual(s.role(c,'a@example.invalid'),'reception')
 def test_http_denials(self):
  import server,tempfile,threading,urllib.request,urllib.error,http.cookiejar,json,os
  with tempfile.TemporaryDirectory() as d:
   old=(server.DB,server.NAMED);server.DB=os.path.join(d,'test.db');server.NAMED=True;server.init()
   with sqlite3.connect(server.DB) as c:s.provision(c,'finance@example.invalid','synthetic-password','finance')
   srv=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);thread=threading.Thread(target=srv.serve_forever);thread.start()
   op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
   def call(path,data=None):
    req=urllib.request.Request('http://127.0.0.1:'+str(srv.server_port)+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    try:
     with op.open(req,timeout=3) as r:return r.status
    except urllib.error.HTTPError as e:return e.code
   try:
    self.assertEqual(call('/api/admin/requests'),401);self.assertEqual(call('/api/login',{'email':'finance@example.invalid','password':'synthetic-password'}),200)
    self.assertEqual(call('/api/billing/staff/list',{}),200)
    for path,data in [('/api/admin/requests',None),('/api/admin/overview',None),('/api/admin/status',{}),('/api/schedule/manage',{}),('/api/admissions/staff/list',{}),('/api/notifications/list',{})]:self.assertEqual(call(path,data),403)
    with sqlite3.connect(server.DB) as c:s.assign(c,'finance@example.invalid','reception')
    self.assertEqual(call('/api/billing/staff/list',{}),401)
   finally:srv.shutdown();thread.join();srv.server_close();server.DB,server.NAMED=old
