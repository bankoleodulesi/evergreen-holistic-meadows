"""Explicit website staff permissions; unknown roles and routes deny access."""
ROLES={'administrator':{'providers','enquiries','admissions','billing','notifications','overview'},'reception':{'enquiries'},'admissions':{'admissions'},'finance':{'billing'},'communications':{'notifications'},'manager':{'overview'}}
def permission(path,method):
 if path=='/api/admin/insurance-finance' and method=='GET':return 'billing'
 if path in ('/api/admin/providers','/api/admin/insurance-documents','/api/admin/insurance-authorizations') and method in ('GET','POST'):return 'providers'
 if method=='GET':return {'/api/admin/overview':'overview','/api/admin/unified':'overview','/api/admin/requests':'enquiries'}.get(path)
 if method=='POST':
  if path in ('/api/claims/staff/list','/api/claims/staff/create','/api/claims/staff/update','/api/claims/staff/analytics','/api/claims/staff/denials','/api/claims/staff/allocate','/api/claims/staff/reconcile-list','/api/claims/staff/finance-requests','/api/claims/staff/finance-review','/api/claims/staff/reverse-allocation','/api/claims/staff/allocation-history','/api/claims/staff/period-list','/api/claims/staff/period-close','/api/claims/staff/period-reopen','/api/claims/staff/periodic','/api/claims/staff/risk','/api/claims/staff/risk-capture','/api/claims/staff/risk-history'):return 'billing'
  if path in ('/api/coverage/staff/list','/api/coverage/staff/review','/api/coverage/staff/audit','/api/pricing/staff/set','/api/pricing/staff/authorize','/api/pricing/staff/list'):return 'billing'
  if path in ('/api/admin/status','/api/schedule/manage'):return 'enquiries'
  for prefix,actions,perm in [('/api/admissions/staff/',('list','update'),'admissions'),('/api/billing/staff/',('list','create'),'billing'),('/api/notifications/',('list','retry'),'notifications')]:
   if path in [prefix+a for a in actions]:return perm
 return None
def allowed(role,path,method):return permission(path,method) in ROLES.get(role,set())
