import unittest,tempfile
from unittest.mock import Mock,patch
import database,billing,staff_identity,ht_coverage,reconciliation,revenue,rbac
class ExecutiveTests(unittest.TestCase):
 def test_reversal(self):
  with tempfile.TemporaryDirectory() as t:
   db=t+'/db';h=Mock();h.authorized.return_value=True;h.path='/api/claims/staff/reverse-allocation'
   with database.connect(db) as c:
    billing.init(c);staff_identity.init(c);ht_coverage.init(c)
    c.execute("INSERT INTO ht_invoices VALUES('i','a',100,'test','simulated_reconciled','2026-12-01')")
    c.execute("INSERT INTO ht_allocations VALUES('a','i','ref','patient',100,'finance','2026-12-01')")
   with patch('staff_identity.principal',return_value=('admin',)),patch('staff_identity.role',return_value='administrator'):
    reconciliation.handle(h,{'id':'a','reason':'test'},db);self.assertEqual(h.reply.call_args.args[0],200)
    reconciliation.handle(h,{'id':'a','reason':'test'},db);self.assertEqual(h.reply.call_args.args[0],409)
   with database.connect(db) as c:
    self.assertEqual(reconciliation.balance(c,'i',100),100);self.assertEqual(revenue.snapshot(c)['open_invoice_cents'],100)
    self.assertEqual(sum(r[1]['reversals'] for r in revenue.periodic(c,'month')['records']),100)
   self.assertFalse(rbac.allowed('reception',h.path,'POST'))
