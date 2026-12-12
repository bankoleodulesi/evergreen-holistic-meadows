import unittest,tempfile
from unittest.mock import Mock,patch
import database,pricing,ht_coverage,billing,accounts,staff_identity,rbac
class PricingTests(unittest.TestCase):
 def test_ranges_and_authorization(self):
  with tempfile.TemporaryDirectory() as t:
   db=t+'/db';h=Mock();h.token.return_value='';h.authorized.return_value=True
   with database.connect(db) as c:
    accounts.init(c);billing.init(c);staff_identity.init(c);ht_coverage.init(c);c.execute("INSERT INTO customers VALUES('a@example.test','x','x','x')")
   def call(module,path,d):
    h.path=path;module.handle(h,d,db);return h.reply.call_args.args[0]
   self.assertEqual(call(pricing,'/api/pricing/rates',{}),200)
   self.assertEqual(call(pricing,'/api/pricing/staff/set',dict(kind='initial',low=30000,high=25000)),400)
   d=dict(owner='a@example.test',amount=24999,description='Test',kind='initial')
   self.assertEqual(call(billing,'/api/billing/staff/create',d),400)
   self.assertEqual(call(billing,'/api/billing/staff/create',dict(d,amount=25000)),201)
   with patch('portal.customer',return_value=('a@example.test',)):
    self.assertEqual(call(ht_coverage,'/api/coverage/save',{'provider':'Aetna'}),200)
    self.assertEqual(call(pricing,'/api/pricing/staff/authorize',dict(owner=d['owner'],status='manual_approved',reference='TEST-1')),200)
    self.assertEqual(call(ht_coverage,'/api/coverage/save',{'provider':'Self-pay'}),200)
   with database.connect(db) as c:self.assertEqual(c.execute('SELECT count(*) FROM ht_authorizations').fetchone()[0],0)
   h.authorized.return_value=False
   self.assertEqual(call(pricing,'/api/pricing/staff/list',{}),401)
   self.assertFalse(rbac.allowed('reception','/api/pricing/staff/set','POST'))
