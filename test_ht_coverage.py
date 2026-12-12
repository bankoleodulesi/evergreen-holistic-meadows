import unittest,tempfile,os
from unittest.mock import Mock,patch
import database,ht_coverage,staff_identity,rbac
class CoverageTests(unittest.TestCase):
 def test_preference_review_isolation(self):
  with tempfile.TemporaryDirectory() as d:
   db=os.path.join(d,'test.db')
   with database.connect(db) as c:ht_coverage.init(c);staff_identity.init(c)
   h=Mock();h.path='/api/coverage/save'
   with patch('portal.customer',return_value=None):ht_coverage.handle(h,{},db);self.assertEqual(h.reply.call_args.args[0],401)
   with patch('portal.customer',return_value=('a@example.com',)):
    ht_coverage.handle(h,{'provider':'Aetna'},db);self.assertEqual(h.reply.call_args.args[0],200)
    ht_coverage.handle(h,{'provider':'invalid'},db);self.assertEqual(h.reply.call_args.args[0],400)
   h.path='/api/coverage/me'
   with patch('portal.customer',return_value=('b@example.com',)):ht_coverage.handle(h,{},db);self.assertIsNone(h.reply.call_args.args[1]['coverage'])
   h.path='/api/coverage/staff/review';h.authorized.return_value=True;h.token.return_value=''
   ht_coverage.handle(h,{'owner':'a@example.com','status':'reviewed'},db);self.assertEqual(h.reply.call_args.args[0],200)
   with database.connect(db) as c:self.assertEqual(c.execute('SELECT status FROM ht_coverage').fetchone()[0],'reviewed');self.assertEqual(c.execute('SELECT count(*) FROM ht_coverage_audit').fetchone()[0],2)
 def test_permissions(self):
  self.assertTrue(rbac.allowed('finance','/api/coverage/staff/audit','POST'));self.assertFalse(rbac.allowed('reception','/api/coverage/staff/audit','POST'))
