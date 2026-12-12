import unittest, tempfile, subprocess, os, urllib.request, urllib.error, json, http.cookiejar, time, socket
class Site(unittest.TestCase):
 def test_workflow(self):
  with tempfile.TemporaryDirectory() as tmp:
   with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
   p=subprocess.Popen(['python','server.py','--port',str(port)],env={**os.environ,'HT_ADMIN_PASSWORD':'synthetic-test-password','HT_DB':tmp+'/test.db'},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
   base=f'http://127.0.0.1:{port}';op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
   def call(path,d=None):
    req=urllib.request.Request(base+path,data=None if d is None else json.dumps(d).encode(),headers={'Content-Type':'application/json'}); 
    try:r=op.open(req,timeout=2)
    except urllib.error.HTTPError as e:r=e
    return r.code,r.read()
   try:
    for i in range(40):
     try:code,body=call('/');break
     except OSError:time.sleep(.1)
    self.assertEqual(code,200);self.assertIn(b'Evergreen Holistic Meadows',body);self.assertEqual(call('/api/admin/requests')[0],401);self.assertEqual(call('/api/requests',{})[0],400)
    d=dict(name='Synthetic User',email='test@example.invalid',phone='+13015550100',service='Senior living & admissions',date='2099-01-01',time='10:00',format='Phone call',consent=True)
    code,body=call('/api/requests',d);self.assertEqual(code,201);ident=json.loads(body)['id'];self.assertEqual(call('/api/login',{'password':'wrong'})[0],401);self.assertEqual(call('/api/login',{'password':'synthetic-test-password'})[0],200);self.assertEqual(json.loads(call('/api/admin/requests')[1])[0]['id'],ident);self.assertEqual(call('/api/admin/status',{'id':ident,'status':'contacted'})[0],200);self.assertEqual(json.loads(call('/api/admin/requests')[1])[0]['status'],'contacted');self.assertEqual(call('/api/schedule/manage',{'id':ident,'action':'confirm','date':'2099-01-01','time':'10:00'})[0],200);self.assertNotIn('10:00',json.loads(call('/api/schedule/availability',{'date':'2099-01-01'})[1])['slots']);self.assertEqual(call('/api/schedule/manage',{'id':ident,'action':'cancel'})[0],200);self.assertIn('10:00',json.loads(call('/api/schedule/availability',{'date':'2099-01-01'})[1])['slots']);self.assertEqual(call('/api/logout',{})[0],200);self.assertEqual(call('/api/admin/requests')[0],401)
    a={'email':'customer@example.invalid','password':'synthetic-password-123'}
    code,body=call('/api/customer/register',a);self.assertEqual(code,201);recovery=json.loads(body)['recovery_code'];self.assertEqual(call('/api/customer/login',a)[0],200);self.assertEqual(call('/api/customer/me',{})[0],200);self.assertEqual(call('/api/admin/requests')[0],401)
    old=next(c.value for h in op.handlers if hasattr(h,'cookiejar') for c in h.cookiejar if c.name=='ht_customer');self.assertEqual(call('/api/customer/login',a)[0],200)
    req=urllib.request.Request(base+'/api/customer/me',data=b'{}',headers={'Cookie':'ht_customer='+old,'Content-Type':'application/json'})
    with self.assertRaises(urllib.error.HTTPError) as rejected:urllib.request.urlopen(req)
    self.assertEqual(rejected.exception.code,401);rejected.exception.close()
    b={**a,'password':'new-synthetic-password','recovery_code':recovery};self.assertEqual(call('/api/customer/recover',b)[0],200);self.assertEqual(call('/api/customer/me',{})[0],401);self.assertEqual(call('/api/customer/recover',b)[0],401);self.assertEqual(call('/api/customer/login',a)[0],401);self.assertEqual(call('/api/customer/login',b)[0],200);self.assertEqual(call('/api/customer/logout',{})[0],200);self.assertEqual(call('/api/customer/me',{})[0],401)
   finally:p.terminate();p.wait()
if __name__=='__main__':unittest.main()
