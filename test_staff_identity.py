import unittest,sqlite3,staff_identity as s
class Staff(unittest.TestCase):
 def test_lifecycle(self):
  with sqlite3.connect(':memory:') as c:
   s.init(c);s.provision(c,'staff@example.invalid','synthetic-password');self.assertIsNone(s.login(c,'staff@example.invalid','incorrect-password'));t=s.login(c,'staff@example.invalid','synthetic-password');self.assertTrue(s.principal(c,t));self.assertNotEqual(c.execute('SELECT token FROM staff_sessions').fetchone()[0],t);s.logout(c,t);self.assertIsNone(s.principal(c,t));t=s.login(c,'staff@example.invalid','synthetic-password');s.disable(c,'staff@example.invalid');self.assertIsNone(s.principal(c,t));self.assertIsNone(s.login(c,'staff@example.invalid','synthetic-password'));self.assertGreaterEqual(c.execute('SELECT count(*) FROM staff_audit').fetchone()[0],6)
