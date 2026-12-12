"""Read-only financial reporting over the existing simulated billing ledger."""
import revenue
PATH='/api/admin/insurance-finance'
def report(c):
 return {'currency':'USD','mode':'simulation','providers':revenue.provider_performance(c),'monthly':revenue.periodic(c,'month')['records'],'ageing':revenue.snapshot(c)['ageing_cents'],'authorizations':dict(c.execute('SELECT status,COUNT(*) FROM insurance_authorizations GROUP BY status').fetchall())}
