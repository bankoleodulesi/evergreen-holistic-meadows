import unittest,tempfile
from unittest.mock import Mock,patch
import database,billing,staff_identity,ht_coverage,reconciliation,revenue
class PartialTests(unittest.TestCase):
 def test_partial_and_filter(self):
  with tempfile.TemporaryDirectory() as t:
   db=t+'/db';h=Mock();h.authorized.return_value=True
   with database.connect(db) as c:
    billing.init(c);staff_identity.init(c);ht_coverage.init(c)
    c.execute("INSERT INTO ht_invoices VALUES('i','a',100,'test','simulated_reconciled','2026-12-01')")
    c.execute("INSERT INTO ht_allocations VALUES('a','i','ref','patient',100,'finance','2026-12-01')")
   def call(action,d):
    h.path='/api/claims/staff/'+action
    with patch('staff_identity.principal',return_value=('admin',)),patch('staff_identity.role',return_value='administrator'):reconciliation.handle(h,d,db)
    return h.reply.call_args.args
   self.assertEqual(call('reverse-allocation',{'id':'a','reason':'test','amount':40})[0],200)
   self.assertEqual(call('reverse-allocation',{'id':'a','reason':'test','amount':61})[0],409)
   with database.connect(db) as c:
    self.assertEqual(reconciliation.balance(c,'i',100),40)
    self.assertEqual(revenue.snapshot(c)['open_invoice_cents'],40)
   self.assertEqual(call('allocation-history',{'query':'ref','start':'2026-12-01','end':'2026-12-01'})[1]['records'][0][8],40)
   self.assertEqual(call('allocation-history',{'query':'missing'})[1]['records'],[])
   self.assertEqual(call('reverse-allocation',{'id':'a','reason':'test'})[0],200)
   self.assertEqual(call('reverse-allocation',{'id':'a','reason':'test'})[0],409)
   with database.connect(db) as c:
    self.assertEqual(reconciliation.balance(c,'i',100),100)
    self.assertEqual(sum(r[1]['reversals'] for r in revenue.periodic(c,'month')['records']),100)
