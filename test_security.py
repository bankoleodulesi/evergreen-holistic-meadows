import unittest,os,security
from unittest.mock import patch
class Security(unittest.TestCase):
 def test_hardened_configuration(self):
  with patch.dict(os.environ,{'HT_HARDENED':'1','HT_REQUIRE_MFA':'1','HT_PUBLIC_ORIGIN':'https://staging.example.invalid'}):
   security.validate(True)
   with self.assertRaises(SystemExit):security.validate(False)
   self.assertTrue(security.cookie('x=y').endswith('; Secure'))
   self.assertTrue(security.origin_allowed({'Origin':'https://staging.example.invalid'}))
   self.assertFalse(security.origin_allowed({'Origin':'https://evil.invalid'}))
   self.assertFalse(security.origin_allowed({}))
   self.assertFalse(security.origin_allowed({'Origin':'https://staging.example.invalid','Sec-Fetch-Site':'cross-site'}))
 def test_http_headers(self):
  import server,threading,urllib.request,urllib.error
  srv=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);t=threading.Thread(target=srv.serve_forever);t.start()
  try:
   with urllib.request.urlopen(f'http://127.0.0.1:{srv.server_port}/') as r:
    self.assertEqual(r.headers['Cache-Control'],'no-store');self.assertIn('camera=()',r.headers['Permissions-Policy'])
   with self.assertRaises(urllib.error.HTTPError) as e:urllib.request.urlopen(f'http://127.0.0.1:{srv.server_port}/assets/')
   self.assertEqual(e.exception.code,403)
  finally:srv.shutdown();t.join();srv.server_close()
