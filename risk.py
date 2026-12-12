"""Synthetic risk monitoring and append-only application snapshots."""
import datetime,json,secrets,hashlib,revenue

def init(c):
 c.execute('CREATE TABLE IF NOT EXISTS ht_risk_snapshots(id TEXT PRIMARY KEY, created TEXT NOT NULL, actor TEXT NOT NULL, payload TEXT NOT NULL, digest TEXT NOT NULL)')

def report(c,today=None):
 today=today or datetime.datetime.now(datetime.timezone.utc).date()
 metrics=revenue.snapshot(c,today); alerts=[]
 for ident,status,created in c.execute('SELECT id,status,created FROM ht_claims'):
  if status not in ('draft','reviewed','simulated_submitted','simulated_denied'):continue
  try: age=(today-datetime.date.fromisoformat(created[:10])).days
  except (ValueError,TypeError):continue
  if age>=30:alerts.append({'claim':ident,'status':status,'age_days':age})
 alerts.sort(key=lambda x:(-x['age_days'],x['claim']))
 return {'as_of':today.isoformat(),'metrics':metrics,'providers':revenue.provider_performance(c),'aged_claim_count':len(alerts),'aged_claims':alerts[:500]}

def capture(c,actor):
 ident=secrets.token_hex(16);created=datetime.datetime.now(datetime.timezone.utc).isoformat();payload=json.dumps(report(c),sort_keys=True,separators=(',',':'));digest=hashlib.sha256(payload.encode()).hexdigest()
 c.execute('INSERT INTO ht_risk_snapshots VALUES(?,?,?,?,?)',(ident,created,actor,payload,digest));return ident

def history(c,before=None):
 args=() if before is None else (before,);where='' if before is None else ' WHERE id<?'
 return [dict(id=r[0],created=r[1],actor=r[2],report=json.loads(r[3]),integrity_ok=hashlib.sha256(r[3].encode()).hexdigest()==r[4]) for r in c.execute('SELECT id,created,actor,payload,digest FROM ht_risk_snapshots'+where+' ORDER BY id DESC LIMIT 20',args)]
