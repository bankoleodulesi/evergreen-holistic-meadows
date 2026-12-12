import unittest,tempfile
from unittest.mock import Mock,patch
import database,billing,staff_identity,ht_coverage,reconciliation,rbac
class PeriodTests(unittest.TestCase):
 def test_close_reopen(self):
  with tempfile.TemporaryDirectory() as t:
   db=t+'/db';h=Mock();h.authorized.return_value=True
   with database.connect(db) as c:
    billing.init(c);staff_identity.init(c);ht_coverage.init(c)
   def call(action,actor,role='administrator'):
    h.path='/api/claims/staff/'+action
    with patch('staff_identity.principal',return_value=(actor,)),patch('staff_identity.role',return_value=role):
     reconciliation.handle(h,{'period':billing.now()[:7]},db)
    return h.reply.call_args.args[0]
   self.assertEqual(call('period-close','f','finance'),403)
   self.assertEqual(call('period-close','a'),200)
   self.assertEqual(call('allocate','f','finance'),409)
   self.assertEqual(call('period-reopen','a'),409)
   self.assertEqual(call('period-reopen','b'),200)
   with database.connect(db) as c:self.assertFalse(reconciliation.closed(c))
   self.assertFalse(rbac.allowed('reception','/api/claims/staff/period-close','POST'))
