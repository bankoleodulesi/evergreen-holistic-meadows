import unittest,tempfile,sqlite3,os
import notifications,admissions
class Notifications(unittest.TestCase):
 def test_outbox(self):
  with tempfile.TemporaryDirectory() as d:
   db=os.path.join(d,'test.db')
   with sqlite3.connect(db) as c:
    c.execute('CREATE TABLE requests(id TEXT,email TEXT,phone TEXT,status TEXT,date TEXT,time TEXT)');admissions.init(c);notifications.init(c)
    c.execute("INSERT INTO requests VALUES('a','a@example.invalid','+15555550100','pending','2099-01-01','10:00')")
    c.execute("INSERT INTO sms_optin VALUES('a')")
    c.execute("UPDATE requests SET status='confirmed'")
    c.execute("INSERT INTO admissions VALUES('b','b@example.invalid','Residential care','2099-01-01','submitted')")
    self.assertEqual(c.execute('SELECT count(*) FROM notifications').fetchone()[0],4)
   self.assertTrue(notifications.process(db,lambda *a:'simulated'))
   def fail(*a):raise RuntimeError()
   self.assertTrue(notifications.process(db,fail))
   with sqlite3.connect(db) as c:self.assertEqual(c.execute('SELECT status FROM notifications ORDER BY id').fetchall(),[('simulated',),('failed',),('pending',),('pending',)])
