import unittest,tempfile
from unittest.mock import Mock,patch
import database,billing,staff_identity,ht_coverage,reconciliation,rbac,revenue
class ReconciliationTests(unittest.TestCase):
 def test_allocations(self):
  with tempfile.TemporaryDirectory() as t:
   db=t+'/db';h=Mock();h.authorized.return_value=True;h.token.return_value='';h.path='/api/claims/staff/allocate'
   with database.connect(db) as c:
    billing.init(c);staff_identity.init(c);ht_coverage.init(c)
    c.execute("INSERT INTO ht_invoices VALUES('i','a',25000,'test','open','now')")
   def add(kind,amount,ref):
    reconciliation.handle(h,dict(invoice='i',kind=kind,amount=amount,reference=ref),db);return h.reply.call_args.args[0]
   self.assertEqual(add('insurer',10000,'a'),409)
   with database.connect(db) as c:c.execute("INSERT INTO ht_claims VALUES('c','i','a','Aetna',25000,'simulated_approved','2026-12-01')")
   self.assertEqual(add('insurer',10000,'a'),201)
   self.assertEqual(add('patient',10000,'a'),409)
   self.assertEqual(add('patient',16000,'b'),409)
   with database.connect(db) as c:self.assertEqual(revenue.snapshot(c)['open_invoice_cents'],15000)
   with patch('staff_identity.principal',return_value=('finance',)),patch('staff_identity.role',return_value='finance'):
    self.assertEqual(add('writeoff',1000,'c'),202)
   self.assertEqual(add('patient',14000,'b'),201)
   ident=None
   with database.connect(db) as c:ident=c.execute('SELECT id FROM ht_finance_requests').fetchone()[0]
   h.path='/api/claims/staff/finance-review'
   with patch('staff_identity.principal',return_value=('finance',)),patch('staff_identity.role',return_value='administrator'):
    reconciliation.handle(h,dict(id=ident,decision='approve'),db);self.assertEqual(h.reply.call_args.args[0],409)
   with patch('staff_identity.principal',return_value=('admin',)),patch('staff_identity.role',return_value='administrator'):
    reconciliation.handle(h,dict(id=ident,decision='approve'),db);self.assertEqual(h.reply.call_args.args[0],200)
    reconciliation.handle(h,dict(id=ident,decision='approve'),db);self.assertEqual(h.reply.call_args.args[0],409)
   h.path='/api/claims/staff/allocate'
   with database.connect(db) as c:self.assertEqual(c.execute('SELECT status FROM ht_invoices').fetchone()[0],'simulated_reconciled');self.assertEqual(revenue.snapshot(c)['open_invoice_cents'],0)
   h.authorized.return_value=False;self.assertEqual(add('patient',1,'d'),401)
   self.assertFalse(rbac.allowed('reception',h.path,'POST'));self.assertTrue(rbac.allowed('finance',h.path,'POST'))
