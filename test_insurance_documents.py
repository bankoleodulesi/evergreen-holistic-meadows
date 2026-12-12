import unittest,tempfile,os,base64
import database,provider_directory as p,insurance_documents as d,rbac
class Documents(unittest.TestCase):
 def test_workflow(self):
  with tempfile.TemporaryDirectory() as t:
   with database.connect(os.path.join(t,'test.db')) as c:
    p.init(c);d.init(c);data={'provider_id':'1','label':'Synthetic agreement','payload':base64.b64encode(b'%PDF-1.4\n%%EOF').decode()};i=d.upload(c,data,'admin');self.assertEqual(d.listing(c)[0]['status'],'pending');self.assertNotIn('payload',d.listing(c)[0]);d.review(c,{'id':i,'status':'verified','attest':True},'admin');self.assertEqual(d.listing(c)[0]['status'],'verified');self.assertEqual(p.listing(c)[0]['status'],'unverified');self.assertEqual(c.execute('SELECT count(*) FROM insurance_document_audit').fetchone()[0],2)
    with self.assertRaises(ValueError):d.review(c,{'id':i,'status':'rejected','attest':True},'admin')
    with self.assertRaises(ValueError):d.upload(c,{**data,'payload':'bad'},'admin')
 def test_permissions(self):
  for method in ('GET','POST'):
   self.assertTrue(rbac.allowed('administrator',d.PATH,method));self.assertFalse(rbac.allowed('finance',d.PATH,method))
