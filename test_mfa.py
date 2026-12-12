import unittest,sqlite3,os,time,base64
from unittest.mock import patch
from cryptography.fernet import Fernet
import staff_identity as s,staff_mfa as m
class MFA(unittest.TestCase):
 def test_enrollment_replay(self):
  with patch.dict(os.environ,{'HT_REQUIRE_MFA':'1','HT_MFA_KEY':Fernet.generate_key().decode()}),sqlite3.connect(':memory:') as c:
   s.init(c);s.provision(c,'a@example.invalid','synthetic-password');c.commit();secret=base64.b32encode(b'12345678901234567890').decode();now=int(time.time())//30
   with patch('staff_mfa.time.time',return_value=now*30):m.enroll(c,'a@example.invalid',secret,m.code(secret,now))
   self.assertIsNone(s.login(c,'a@example.invalid','synthetic-password'))
   with patch('staff_mfa.time.time',return_value=(now+1)*30):
    otp=m.code(secret,now+1);self.assertTrue(s.login(c,'a@example.invalid','synthetic-password',otp));self.assertIsNone(s.login(c,'a@example.invalid','synthetic-password',otp))
   self.assertNotEqual(c.execute('SELECT secret FROM staff_mfa').fetchone()[0],secret)
