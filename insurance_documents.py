"""Staff-only provider agreement evidence; no resident documents."""
import base64,binascii,hashlib,secrets,datetime
MAX=2*1024*1024
PATH='/api/admin/insurance-documents'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def init(c):
 c.execute('CREATE TABLE IF NOT EXISTS insurance_documents(id TEXT PRIMARY KEY, provider_id TEXT NOT NULL, label TEXT NOT NULL, payload TEXT NOT NULL, sha256 TEXT NOT NULL, status TEXT NOT NULL, created TEXT NOT NULL, actor TEXT NOT NULL)')
 c.execute('CREATE TABLE IF NOT EXISTS insurance_document_audit(id TEXT PRIMARY KEY, document_id TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL, created TEXT NOT NULL)')
def audit(c,i,actor,action):c.execute('INSERT INTO insurance_document_audit VALUES(?,?,?,?,?)',(secrets.token_hex(16),i,actor,action,now()))
def listing(c):return [dict(zip(('id','provider_id','label','sha256','status','created','actor'),r)) for r in c.execute('SELECT id,provider_id,label,sha256,status,created,actor FROM insurance_documents ORDER BY created DESC LIMIT 500')]
def upload(c,d,actor):
 p=d.get('provider_id');label=d.get('label');encoded=d.get('payload')
 if not isinstance(p,str) or not isinstance(label,str) or not 1<=len(label.strip())<=120 or not isinstance(encoded,str) or len(encoded)>4*((MAX+2)//3):raise ValueError('Invalid document')
 try:b=base64.b64decode(encoded,validate=True)
 except (ValueError,binascii.Error):raise ValueError('Invalid encoding')
 if not b.startswith(b'%PDF-') or not 0<len(b)<=MAX or not b.rstrip().endswith(b'%%EOF'):raise ValueError('PDF required, maximum 2 MiB')
 if not c.execute('SELECT id FROM provider_directory WHERE id=?',(p,)).fetchone():raise ValueError('Unknown provider')
 i=secrets.token_hex(16);c.execute('INSERT INTO insurance_documents VALUES(?,?,?,?,?,?,?,?)',(i,p,label.strip(),encoded,hashlib.sha256(b).hexdigest(),'pending',now(),actor));audit(c,i,actor,'uploaded');return i
def review(c,d,actor):
 i=d.get('id');state=d.get('status')
 if not isinstance(i,str) or state not in ('verified','rejected') or d.get('attest') is not True:raise ValueError('Review attestation required')
 cur=c.execute("UPDATE insurance_documents SET status=? WHERE id=? AND status='pending'",(state,i))
 if cur.rowcount!=1:raise ValueError('Unknown or already reviewed document')
 audit(c,i,actor,state);return i
