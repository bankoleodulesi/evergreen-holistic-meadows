import unittest,tempfile,sqlite3
import admissions
from unittest.mock import patch
class H:
 def __init__(self,path,staff=False):self.path=path;self.staff=staff
 def authorized(self):return self.staff
 def reply(self,code,data):return code,data
class Admissions(unittest.TestCase):
 def test_workflow(self):
  with tempfile.TemporaryDirectory() as t:
   db=t+'/db';
   with sqlite3.connect(db) as c:admissions.init(c)
   def call(path,d={},owner='a',staff=False):
    with patch('portal.customer',return_value=(owner,) if owner else None):return admissions.handle(H('/api/admissions/'+path,staff),d,db)
   self.assertEqual(call('list',owner=None)[0],401)
   self.assertEqual(call('submit',{})[0],400)
   code,data=call('submit',dict(care='Residential care',preferred_date='2099-01-01',consent=True));self.assertEqual(code,201);i=data['id']
   self.assertEqual(call('list',owner='b')[1]['applications'],[])
   self.assertEqual(call('update',dict(id=i,status='withdrawn'),owner='b')[0],404)
   self.assertEqual(call('staff/list')[0],401)
   self.assertEqual(call('staff/update',dict(id=i,status='approved'),staff=True)[0],409)
   self.assertEqual(call('staff/update',dict(id=i,status='review'),staff=True)[0],200)
   self.assertEqual(call('staff/update',dict(id=i,status='approved'),staff=True)[0],200)
   self.assertEqual(call('list')[1]['applications'][0]['status'],'approved')
   with sqlite3.connect(db) as c:self.assertEqual(c.execute('select count(*) from admission_events').fetchone()[0],3)

   self.assertEqual(call('onboarding',dict(id=i),owner='b')[0],404)
   self.assertEqual(call('task',dict(id=i,task='orientation',done=True))[0],403)
   self.assertEqual(call('staff/task',dict(id=i,task='orientation',done=True),staff=True)[0],200)
   self.assertTrue(call('onboarding',dict(id=i))[1]['tasks'][0]['done'])
   self.assertEqual(call('staff/task',dict(id=i,task='invalid',done=True),staff=True)[0],400)
