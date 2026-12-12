import unittest,tempfile
from unittest.mock import Mock,patch
import database,claims,billing,accounts,staff_identity,ht_coverage,rbac
class ClaimsTests(unittest.TestCase):
 def test_workflow(self):
  with tempfile.TemporaryDirectory() as t:
   db=t+'/db';h=Mock();h.authorized.return_value=True;h.token.return_value=''
   with database.connect(db) as c:
    accounts.init(c);billing.init(c);staff_identity.init(c);ht_coverage.init(c)
    c.execute("INSERT INTO ht_invoices VALUES('i','a',25000,'test','open','now')")
    c.execute("INSERT INTO ht_coverage VALUES('a','Aetna','reviewed')")
   def call(action,d):
    h.path='/api/claims/staff/'+action;claims.handle(h,d,db);return h.reply.call_args.args[0]
   self.assertEqual(call('create',{'invoice':'i'}),409)
   with database.connect(db) as c:c.execute("INSERT INTO ht_authorizations VALUES('a','Aetna','manual_approved','TEST')")
   self.assertEqual(call('create',{'invoice':'i'}),201);ident=h.reply.call_args.args[1]['id']
   self.assertEqual(call('create',{'invoice':'i'}),409)
   self.assertEqual(call('update',{'id':ident,'status':'simulated_approved'}),409)
   with patch('portal.customer',return_value=('a',)):
    h.path='/api/billing/customer/simulate';billing.handle(h,{'id':'i'},db);self.assertEqual(h.reply.call_args.args[0],409)
   for status in ('reviewed','simulated_submitted','simulated_denied','reviewed','simulated_submitted','simulated_approved'):
    self.assertEqual(call('update',{'id':ident,'status':status,'reason':'coverage'}),200)
   h.authorized.return_value=False;self.assertEqual(call('list',{}),401)
   self.assertFalse(rbac.allowed('reception','/api/claims/staff/list','POST'))
   self.assertTrue(rbac.allowed('finance','/api/claims/staff/list','POST'))
   with database.connect(db) as c:self.assertEqual(c.execute('SELECT count(*) FROM ht_coverage_audit').fetchone()[0],8)
