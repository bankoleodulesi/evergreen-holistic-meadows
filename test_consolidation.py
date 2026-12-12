import unittest, database, sqlite3, tempfile, threading, http.client, server
class Consolidation(unittest.TestCase):
 def test_connection_closes_and_rolls_back(self):
  with tempfile.TemporaryDirectory() as tmp:
   path=tmp+'/db'
   with database.connect(path) as c:c.execute('CREATE TABLE t(x)')
   with self.assertRaises(sqlite3.ProgrammingError):c.execute('SELECT 1')
   with self.assertRaises(ValueError):
    with database.connect(path) as c:
     c.execute('INSERT INTO t VALUES(1)');raise ValueError()
   with database.connect(path) as c:self.assertEqual(c.execute('SELECT count(*) FROM t').fetchone()[0],0)
 def test_invalid_json_and_cache(self):
  srv=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);t=threading.Thread(target=srv.serve_forever);t.start()
  try:
   for body in ('[]','{','null'):
    c=http.client.HTTPConnection('127.0.0.1',srv.server_port);c.request('POST','/api/login',body,{'Content-Type':'application/json'});r=c.getresponse();self.assertEqual(r.status,400);self.assertEqual(r.getheader('Cache-Control'),'no-store');r.read();c.close()
  finally:srv.shutdown();t.join();srv.server_close()
