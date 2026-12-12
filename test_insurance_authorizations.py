import unittest,tempfile,os
import database,provider_directory as p,insurance_authorizations as a,rbac
class Authorization(unittest.TestCase):
 def test_workflow(self):
  with tempfile.TemporaryDirectory() as t:
   db=os.path.join(t,'test.db')
   with database.connect(db) as c:p.init(c);a.init(c)
   d={'action':'create','provider_id':'1','case_ref':'TEST-1'}
   with self.assertRaises(ValueError):
    with database.connect(db) as c:a.save(c,d,'admin')
   with database.connect(db) as c:p.save(c,{'id':'1','name':'Wellpoint','status':'confirmed','attest':True},'admin')
   with database.connect(db) as c:i=a.save(c,d,'admin')
   with database.connect(db) as c:self.assertEqual(a.listing(c)[0]['status'],'pending')
   decision={'action':'decision','id':i,'status':'approved','decision_ref':'EXT-1','attest':True}
   with database.connect(db) as c:a.save(c,decision,'admin')
   with database.connect(db) as c:self.assertEqual(a.listing(c)[0]['status'],'approved');self.assertEqual(c.execute('SELECT count(*) FROM insurance_authorization_audit').fetchone()[0],2)
   with self.assertRaises(ValueError):
    with database.connect(db) as c:a.save(c,decision,'admin')
 def test_permissions(self):
  for m in ('GET','POST'):
   self.assertTrue(rbac.allowed('administrator',a.PATH,m));self.assertFalse(rbac.allowed('finance',a.PATH,m))
