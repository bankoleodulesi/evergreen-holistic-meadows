"""Operator-provisioned TOTP, encrypted at rest; staging only."""
import os, base64, secrets, time, hmac, hashlib, struct, re
from cryptography.fernet import Fernet

def cipher(): return Fernet(os.environ['HT_MFA_KEY'].encode())
def init(c): c.execute('CREATE TABLE IF NOT EXISTS staff_mfa(email TEXT PRIMARY KEY,secret TEXT NOT NULL,last_step INTEGER NOT NULL)')
def code(secret,step):
 key=base64.b32decode(secret); d=hmac.new(key,struct.pack('>Q',step),hashlib.sha1).digest(); i=d[-1]&15
 return str((int.from_bytes(d[i:i+4],'big')&0x7fffffff)%1000000).zfill(6)
def enroll(c,email,secret,confirmation):
 if not hmac.compare_digest(code(secret,int(time.time())//30),confirmation): raise ValueError('Invalid confirmation code')
 if not c.execute('SELECT 1 FROM staff_users WHERE email=? AND active=1',(email,)).fetchone(): raise ValueError('Unknown active staff')
 c.execute('BEGIN IMMEDIATE')
 c.execute('DELETE FROM staff_mfa WHERE email=?',(email,));c.execute('INSERT INTO staff_mfa VALUES(?,?,?)',(email,cipher().encrypt(secret.encode()).decode(),int(time.time())//30));c.execute('DELETE FROM staff_sessions WHERE email=?',(email,))
def verify(c,email,otp):
 if not isinstance(otp,str) or not re.fullmatch(r'[0-9]{6}',otp):return False
 r=c.execute('SELECT secret,last_step FROM staff_mfa WHERE email=?',(email,)).fetchone()
 if not r:return False
 secret=cipher().decrypt(r[0].encode()).decode(); now=int(time.time())//30
 for step in (now-1,now,now+1):
  if step>r[1] and hmac.compare_digest(code(secret,step),otp):
   return c.execute('UPDATE staff_mfa SET last_step=? WHERE email=? AND last_step<?',(step,email,step)).rowcount==1
 return False
if __name__=='__main__':
 import server,database,staff_identity,sys,getpass
 email=sys.argv[1].lower();server.init();cipher();secret=base64.b32encode(secrets.token_bytes(20)).decode()
 print('Add a time-based account to your authenticator using this private key:',secret)
 with database.connect(server.DB) as c:
  enroll(c,email,secret,getpass.getpass('Current authenticator code: '));staff_identity.audit(c,email,'mfa_enrolled')
 print('Enrolled; wait for next code before login.')
