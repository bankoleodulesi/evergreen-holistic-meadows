"""Website database adapter. PostgreSQL is opt-in via HT_DB=postgresql.
Use libpq PGHOST, PGPORT, PGUSER, PGPASSWORD, PGDATABASE, PGSSLROOTCERT.
"""
import sqlite3, os
Row=sqlite3.Row
try:
 import psycopg
 IntegrityError=(sqlite3.IntegrityError,psycopg.IntegrityError)
except ImportError:
 psycopg=None
 IntegrityError=sqlite3.IntegrityError
class HybridRow(dict):
 def __getitem__(self,key):
  return tuple(self.values())[key] if isinstance(key,int) else super().__getitem__(key)
def hybrid(cursor):
 names=[c.name for c in cursor.description] if cursor.description else []
 return lambda values: HybridRow(zip(names,values))
class PG:
 postgres=True
 row_factory=None
 def __init__(self):
  if psycopg is None:raise RuntimeError('Install requirements-postgres.txt')
  self.raw=psycopg.connect('',sslmode='verify-full',connect_timeout=15)
 def __enter__(self):
  self.raw.__enter__();return self
 def __exit__(self,*args):return self.raw.__exit__(*args)
 def commit(self):self.raw.commit()
 def execute(self,sql,args=()):
  cur=self.raw.cursor(row_factory=hybrid if self.row_factory else psycopg.rows.tuple_row)
  if sql=='BEGIN IMMEDIATE':
   return cur.execute('SELECT pg_advisory_xact_lock(72818417)')
  # All existing parameter markers are outside SQL string literals.
  sql=sql.replace('i.rowid DESC','i.created DESC, i.id DESC').replace('r.rowid DESC','r.id DESC').replace('rowid DESC','id DESC')
  return cur.execute(sql.replace('?', '%s'),args if args else None)
 def executescript(self,sql):
  for statement in sql.split(';'):
   if statement.strip():self.execute(statement)
class SQLite(sqlite3.Connection):
 def __exit__(self,*args):
  try:return super().__exit__(*args)
  finally:self.close()
def connect(db):
 return PG() if db=='postgresql' else sqlite3.connect(db,factory=SQLite)
