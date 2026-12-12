import secrets, datetime
import database
NAMES=['Wellpoint','Aetna','Cigna','UnitedHealthcare','CareFirst BlueCross BlueShield','Johns Hopkins Healthcare Solutions','Humana','Medicare','Medicaid','Aetna Better Health','CareFirst Community Health Plan Maryland','JAI Medical Systems','Kaiser Permanente — Medicaid only','Maryland Physicians Care','MedStar Family Choice','Priority Partners','UnitedHealthcare Community Plan']
STATES=('unverified','confirmed','inactive')
def init(c):
 c.execute('CREATE TABLE IF NOT EXISTS provider_directory(id TEXT PRIMARY KEY,name TEXT NOT NULL UNIQUE,status TEXT NOT NULL,updated TEXT NOT NULL)')
 c.execute('CREATE TABLE IF NOT EXISTS provider_directory_audit(id TEXT PRIMARY KEY,provider_id TEXT NOT NULL,actor TEXT NOT NULL,detail TEXT NOT NULL,created TEXT NOT NULL)')
 for i,name in enumerate(NAMES):c.execute('INSERT INTO provider_directory VALUES(?,?,?,?) ON CONFLICT(id) DO NOTHING',(str(i+1),name,'unverified','initial'))
def listing(c,public=False):
 return [dict(zip(('id','name','status','updated'),r)) for r in c.execute('SELECT id,name,status,updated FROM provider_directory '+("WHERE status <> 'inactive' " if public else '')+'ORDER BY name')]
def save(c,d,actor):
 name=d.get('name'); status=d.get('status'); ident=d.get('id')
 if not isinstance(name,str) or not 1<=len(name.strip())<=160 or status not in STATES or (ident is not None and not isinstance(ident,str)):raise ValueError('Invalid provider')
 name=name.strip(); now=datetime.datetime.now(datetime.timezone.utc).isoformat();c.execute('BEGIN IMMEDIATE')
 old=c.execute('SELECT name,status FROM provider_directory WHERE id=?',(ident,)).fetchone() if ident else None
 if ident and not old:raise ValueError('Unknown provider')
 if c.execute('SELECT id FROM provider_directory WHERE lower(name)=lower(?) AND id<>?',(name,ident or '')).fetchone():raise ValueError('Duplicate provider')
 if status=='confirmed' and d.get('attest') is not True:raise ValueError('Confirm documented participation first')
 if old:c.execute('UPDATE provider_directory SET name=?,status=?,updated=? WHERE id=?',(name,status,now,ident))
 else:
  ident=secrets.token_hex(12);c.execute('INSERT INTO provider_directory VALUES(?,?,?,?)',(ident,name,status,now))
 c.execute('INSERT INTO provider_directory_audit VALUES(?,?,?,?,?)',(secrets.token_hex(12),ident,actor,str(tuple(old) if old else 'new')+' -> '+name+' / '+status,now))
 return ident
