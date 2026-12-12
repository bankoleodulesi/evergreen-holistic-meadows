import unittest, sqlite3, tempfile, time
from unittest.mock import patch,Mock
import portal,accounts
class Portal(unittest.TestCase):
 def test_bridge(self):
  with tempfile.TemporaryDirectory() as tmp:
   db=tmp+'/test.db';h=Mock();h.headers={'Cookie':'ht_customer=abc'};h.path='/api/family/read';h.reply.side_effect=lambda code,data:(code,data)
   with sqlite3.connect(db) as c:accounts.init(c);c.execute('INSERT INTO customer_sessions VALUES(?,?,?)',(accounts.digest('abc'),'a@example.invalid',int(time.time())+100))
   d={'email':'family@example.invalid','password':'synthetic-password'}
   with patch('portal.upstream',side_effect=[(200,{},'sid=abc'),(200,{'resident':'Synthetic','kind':'family'},''),(200,{'entries':[{'kind':'care_update','body':'Test','created':1}]},''),(200,{},'')]) as api:
    self.assertEqual(portal.handle(h,d,db)[0],200);self.assertEqual(api.call_args_list[-1].args[1],'/api/logout')
   with patch('portal.upstream',side_effect=[(200,{},'sid=abc'),(403,{},''),(200,{},'')]):self.assertEqual(portal.handle(h,d,db)[0],403)
   h.headers={};self.assertEqual(portal.handle(h,d,db)[0],401)
