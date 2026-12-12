import unittest,sqlite3,billing,revenue
class ProviderTests(unittest.TestCase):
 def test_outcomes_and_reversals(self):
  with sqlite3.connect(':memory:') as c:
   billing.init(c)
   for i,status in enumerate(('simulated_approved','simulated_denied','draft')):
    c.execute('INSERT INTO ht_claims VALUES(?,?,?,?,?,?,?)',(str(i),str(i),'owner','Aetna',10000,status,'2026-12-01'))
   c.execute("INSERT INTO ht_allocations VALUES('a','0','ref','insurer',8000,'staff','2026-12-01')")
   c.execute("INSERT INTO ht_partial_reversals VALUES('p','a',2000,'admin','test','2026-12-02')")
   g=revenue.provider_performance(c)['Aetna'];self.assertEqual(g['approval_rate'],50);self.assertEqual(g['denial_rate'],50);self.assertEqual(g['net_remittance_cents'],6000);self.assertEqual(revenue.reversal_events(c)[0][1],2000)
   c.execute("UPDATE ht_claims SET status='draft'");self.assertIsNone(revenue.provider_performance(c)['Aetna']['approval_rate'])
