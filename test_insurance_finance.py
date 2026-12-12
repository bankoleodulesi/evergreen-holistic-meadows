import unittest,sqlite3,billing,insurance_authorizations,insurance_finance,rbac
class Finance(unittest.TestCase):
 def test_report(self):
  with sqlite3.connect(':memory:') as c:
   billing.init(c);insurance_authorizations.init(c)
   self.assertEqual(insurance_finance.report(c)['monthly'],[])
   c.execute("INSERT INTO ht_invoices VALUES('i','synthetic',12345,'test','open','2026-12-01')")
   c.execute("INSERT INTO ht_claims VALUES('c','i','synthetic','test',12345,'draft','2026-12-01')")
   r=insurance_finance.report(c);self.assertEqual(r['monthly'][0][1]['billed'],12345);self.assertEqual(r['providers']['test']['claims'],1)
 def test_permissions(self):
  for role in ('administrator','finance'):self.assertTrue(rbac.allowed(role,insurance_finance.PATH,'GET'))
  for role in ('reception','admissions','manager','communications'):self.assertFalse(rbac.allowed(role,insurance_finance.PATH,'GET'))
  self.assertFalse(rbac.allowed('administrator',insurance_finance.PATH,'POST'))
