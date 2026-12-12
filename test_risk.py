import unittest,sqlite3,datetime,billing,risk,rbac
class RiskTests(unittest.TestCase):
 def test_capture(self):
  with sqlite3.connect(':memory:') as c:
   billing.init(c);risk.init(c)
   c.execute("INSERT INTO ht_claims VALUES('c','i','a','Aetna',25000,'draft','2020-01-01')")
   self.assertEqual(risk.report(c,datetime.date(2026,12,12))['aged_claim_count'],1)
   risk.capture(c,'finance');c.execute("UPDATE ht_claims SET status='cancelled'")
   self.assertEqual(risk.report(c)['aged_claim_count'],0);h=risk.history(c)[0];self.assertTrue(h['integrity_ok']);self.assertEqual(h['report']['aged_claim_count'],1)
  self.assertTrue(rbac.allowed('finance','/api/claims/staff/risk','POST'));self.assertFalse(rbac.allowed('reception','/api/claims/staff/risk','POST'))
