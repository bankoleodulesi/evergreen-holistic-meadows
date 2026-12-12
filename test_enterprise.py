import unittest,tempfile,os,sqlite3
import server,enterprise
class Enterprise(unittest.TestCase):
 def test_aggregate(self):
  with tempfile.TemporaryDirectory() as d:
   old=server.DB;server.DB=os.path.join(d,'test.db')
   try:
    server.init();self.assertEqual(enterprise.snapshot(server.DB)['appointments'],0)
    with sqlite3.connect(server.DB) as c:
     c.execute("INSERT INTO requests VALUES('x','private','private','private','service','2099-01-01','09:00','Phone call','pending')")
    data=enterprise.snapshot(server.DB);self.assertEqual(data['enquiries'],{'pending':1});self.assertNotIn('private',str(data));self.assertEqual(data['simulated_payment_cents'],0)
   finally:server.DB=old
