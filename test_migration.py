import unittest, sqlite3
from migrate_staging import migrate, TABLES, EPHEMERAL
class Target:
 def __init__(self,db): self.db=db
 def execute(self,sql,args=()):
  if sql.startswith(('ALTER TABLE','SELECT setval')): return None
  return self.db.execute(sql,args)
class MigrationTest(unittest.TestCase):
 def test_copy_and_reject_nonempty(self):
  with sqlite3.connect(':memory:') as src, sqlite3.connect(':memory:') as dst:
   for t in TABLES+EPHEMERAL:
    for c in (src,dst): c.execute(f'CREATE TABLE {t}(id TEXT)')
    src.execute(f'INSERT INTO {t} VALUES (?)',('synthetic',))
   self.assertEqual(migrate(src,Target(dst)),dict.fromkeys(TABLES,1))
   for t in EPHEMERAL: self.assertEqual(dst.execute(f'SELECT count(*) FROM {t}').fetchone()[0],0)
   with self.assertRaises(ValueError): migrate(src,Target(dst))
