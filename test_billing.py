import unittest,tempfile,sqlite3
from unittest.mock import patch
import billing,accounts
from test_admissions import H
class Billing(unittest.TestCase):
 def test_billing(self):
  with tempfile.TemporaryDirectory() as t:
   db=t+'/db'
   with sqlite3.connect(db) as c:
    accounts.init(c);billing.init(c);c.execute("INSERT INTO customers VALUES('a@example.test','x','x','x')")
   def call(path,d={},owner='a@example.test',staff=False):
    with patch('portal.customer',return_value=(owner,) if owner else None):return billing.handle(H('/api/billing/'+path,staff),d,db)
   self.assertEqual(call('list',owner=None)[0],401)
   d=dict(owner='a@example.test',amount=12500,description='Synthetic service')
   self.assertEqual(call('staff/create',d)[0],401)
   self.assertEqual(call('staff/create',dict(d,amount=-1),staff=True)[0],400)
   code,j=call('staff/create',d,staff=True);self.assertEqual(code,201);i=j['id']
   self.assertEqual(call('list',owner='b')[1]['invoices'],[])
   self.assertEqual(call('simulate',{'id':i},owner='b')[0],404)
   p=call('simulate',{'id':i,'amount':1});self.assertEqual(p[0],200);self.assertEqual(p,call('simulate',{'id':i}))
   row=call('staff/list',staff=True)[1]['invoices'][0];self.assertEqual(row['amount'],12500);self.assertEqual(row['status'],'simulated_paid')
   with sqlite3.connect(db) as c:self.assertEqual(c.execute('SELECT count(*),sum(amount) FROM ht_payments').fetchone(),(1,12500))
