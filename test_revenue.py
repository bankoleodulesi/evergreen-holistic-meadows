import unittest,sqlite3,datetime,revenue,billing,rbac
class RevenueTests(unittest.TestCase):
 def test_snapshot(self):
  with sqlite3.connect(':memory:') as c:
   billing.init(c)
   c.execute("INSERT INTO ht_invoices VALUES('i','a',25000,'test','open','now')")
   c.execute("INSERT INTO ht_claims VALUES('c','i','a','Aetna',25000,'simulated_denied','2026-10-01')")
   j=revenue.snapshot(c,datetime.date(2026,12,11));self.assertEqual(j['open_claim_cents'],25000);self.assertEqual(j['ageing_cents']['61-90'],25000);self.assertEqual(j['statuses']['simulated_denied']['count'],1)
   c.execute("UPDATE ht_invoices SET status='simulated_paid'");j=revenue.snapshot(c);self.assertEqual(j['open_claim_cents'],0);self.assertEqual(j['claim_invoice_mismatches'],1)
  self.assertTrue(rbac.allowed('finance','/api/claims/staff/analytics','POST'));self.assertFalse(rbac.allowed('reception','/api/claims/staff/analytics','POST'))
