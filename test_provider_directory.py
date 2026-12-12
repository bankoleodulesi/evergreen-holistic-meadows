import unittest,tempfile,os
import database,provider_directory as p,rbac
class Directory(unittest.TestCase):
 def test_lifecycle(self):
  with tempfile.TemporaryDirectory() as t:
   db=os.path.join(t,'test.db')
   with database.connect(db) as c:p.init(c)
   with database.connect(db) as c:
    self.assertEqual(len(p.listing(c,True)),17)
    self.assertTrue(all(r['status']=='unverified' for r in p.listing(c)))
    with self.assertRaises(ValueError):p.save(c,{'name':'New','status':'confirmed'},'test')
   with database.connect(db) as c:ident=p.save(c,{'name':'New','status':'confirmed','attest':True},'test')
   with database.connect(db) as c:p.save(c,{'id':ident,'name':'New','status':'inactive'},'test')
   with database.connect(db) as c:
    p.init(c);self.assertEqual(len(p.listing(c,True)),17);self.assertEqual(len(p.listing(c)),18);self.assertEqual(c.execute('SELECT count(*) FROM provider_directory_audit').fetchone()[0],2)
 def test_permissions(self):
  for method in ('GET','POST'):
   self.assertTrue(rbac.allowed('administrator','/api/admin/providers',method));self.assertFalse(rbac.allowed('finance','/api/admin/providers',method))
