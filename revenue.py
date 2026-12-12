"""Read-only synthetic revenue snapshot; amounts are integer USD cents."""
import datetime

def snapshot(c, today=None):
 today=today or datetime.datetime.now(datetime.timezone.utc).date()
 statuses={}; providers={}; ageing={k:0 for k in ('0-30','31-60','61-90','91+','unknown')}; outstanding=0; mismatch=0
 for provider,amount,status,created,invoice_status,invoice in c.execute('SELECT c.provider,c.amount,c.status,c.created,i.status,c.invoice FROM ht_claims c LEFT JOIN ht_invoices i ON i.id=c.invoice'):
  for group,key in ((statuses,status),(providers,provider)):
   entry=group.setdefault(key,{'count':0,'cents':0});entry['count']+=1;entry['cents']+=amount
  if status!='cancelled' and invoice_status not in ('open','simulated_reconciled'):mismatch+=1
  if status!='cancelled' and invoice_status=='open':
   from reconciliation import balance
   amount=balance(c,invoice,amount)
   outstanding+=amount
   try:
    days=(today-datetime.date.fromisoformat(created[:10])).days
    key='unknown' if days<0 else '0-30' if days<=30 else '31-60' if days<=60 else '61-90' if days<=90 else '91+'
   except (ValueError,TypeError):key='unknown'
   ageing[key]+=amount
 invoices=c.execute("SELECT COALESCE(SUM(amount),0) FROM ht_invoices WHERE status='open'").fetchone()[0]
 invoices-=c.execute("SELECT COALESCE(SUM(a.amount-COALESCE((SELECT SUM(pr.amount) FROM ht_partial_reversals pr WHERE pr.allocation=a.id),0)),0) FROM ht_allocations a JOIN ht_invoices i ON i.id=a.invoice WHERE i.status='open' AND a.id NOT IN (SELECT allocation FROM ht_reversals)").fetchone()[0]
 payments=c.execute("SELECT COALESCE(SUM(amount),0) FROM ht_payments WHERE mode='simulation'").fetchone()[0]
 return {'statuses':statuses,'providers':providers,'ageing_cents':ageing,'open_invoice_cents':invoices,'open_claim_cents':outstanding,'simulated_payment_cents':payments,'claim_invoice_mismatches':mismatch}


def periodic(c, period):
 if period not in ('day','week','month','year'):raise ValueError('Invalid period')
 groups={}
 def add(created,kind,amount):
  try: day=datetime.date.fromisoformat(created[:10])
  except (ValueError,TypeError):return
  key=day.isoformat() if period=='day' else (day-datetime.timedelta(days=day.weekday())).isoformat() if period=='week' else day.isoformat()[:7] if period=='month' else str(day.year)
  g=groups.setdefault(key,dict(billed=0,payments=0,insurer=0,patient=0,writeoff=0,reversals=0));g[kind]+=amount
 for amount,created in c.execute('SELECT amount,created FROM ht_invoices'):add(created,'billed',amount)
 for amount,created in c.execute("SELECT amount,created FROM ht_payments WHERE mode='simulation'"):add(created,'payments',amount)
 for kind,amount,created in c.execute('SELECT kind,amount,created FROM ht_allocations'):add(created,kind,amount)
 for amount,created in c.execute('SELECT a.amount,r.created FROM ht_reversals r JOIN ht_allocations a ON a.id=r.allocation'):add(created,'reversals',amount)
 for amount,created in c.execute('SELECT amount,created FROM ht_partial_reversals'):add(created,'reversals',amount)
 for g in groups.values():g['net_allocations']=g['insurer']+g['patient']+g['writeoff']-g['reversals']
 return {'period':period,'records':[[k,groups[k]] for k in sorted(groups,reverse=True)[:366]]}

def provider_performance(c):
 """Current claim outcomes and net simulated insurer allocations, not cash receipts."""
 groups={}
 for provider,amount,status,invoice in c.execute('SELECT provider,amount,status,invoice FROM ht_claims'):
  g=groups.setdefault(provider,dict(claims=0,billed_cents=0,approved=0,denied=0,net_remittance_cents=0))
  g['claims']+=1;g['billed_cents']+=amount
  g['approved']+=int(status=='simulated_approved');g['denied']+=int(status=='simulated_denied')
  g['net_remittance_cents']+=c.execute("SELECT COALESCE(SUM(a.amount-COALESCE((SELECT SUM(p.amount) FROM ht_partial_reversals p WHERE p.allocation=a.id),0)),0) FROM ht_allocations a WHERE a.invoice=? AND a.kind='insurer' AND a.id NOT IN (SELECT allocation FROM ht_reversals)",(invoice,)).fetchone()[0]
 for g in groups.values():
  n=g['approved']+g['denied'];g['approval_rate']=round(100*g['approved']/n,2) if n else None;g['denial_rate']=round(100*g['denied']/n,2) if n else None
 return groups

def reversal_events(c):
 return [list(r) for r in c.execute('SELECT allocation,amount,actor,reason,created FROM (SELECT r.allocation,a.amount,r.actor,r.reason,r.created FROM ht_reversals r JOIN ht_allocations a ON a.id=r.allocation UNION ALL SELECT allocation,amount,actor,reason,created FROM ht_partial_reversals) AS events ORDER BY created DESC,allocation DESC LIMIT 500')]
