import csv
import hashlib
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from retail_insights import generate, load_database, ROOT, SCHEMA


class MetricsTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.db.executescript(SCHEMA)
        self.db.execute("INSERT INTO stores VALUES('S1','Punto','Zona')")
        self.db.executemany('INSERT INTO products VALUES(?,?,?)', [('P1','Uno','A'),('P2','Dos','A')])
        self.db.executescript((ROOT/'sql/metrics.sql').read_text(encoding='utf-8'))

    def tearDown(self):
        self.db.close()

    def test_missing_inventory_is_distinct_from_zero(self):
        self.db.executemany('INSERT INTO sales VALUES(?,?,?,?)', [('2026-08-03','S1','P1',1),('2026-08-03','S1','P2',2)])
        self.db.execute("INSERT INTO inventory VALUES('2026-08-07','S1','P1',0)")
        self.assertEqual(self.db.execute('SELECT expected_pairs, observed_pairs, available_pairs,low_stock_pairs,coverage,observed_availability FROM store_weekly').fetchone(),(2,1,0,1,0.5,0.0))
        self.assertIsNone(self.db.execute("SELECT stock_units FROM weekly_detail WHERE sku='P2'").fetchone()[0])

    def test_latest_observation_and_sunday_age(self):
        self.db.execute("INSERT INTO sales VALUES('2026-08-03','S1','P1',1)")
        self.db.executemany('INSERT INTO inventory VALUES(?,?,?,?)', [('2026-08-03','S1','P1',0),('2026-08-07','S1','P1',9)])
        self.assertEqual(self.db.execute('SELECT stock_units,age_days FROM weekly_detail').fetchone(),(9,2))

    def test_previous_week_is_not_carried_forward_and_zero_base_has_no_growth(self):
        self.db.executemany('INSERT INTO sales VALUES(?,?,?,?)',[('2026-08-03','S1','P1',0),('2026-08-10','S1','P1',2)])
        self.db.execute("INSERT INTO inventory VALUES('2026-08-07','S1','P1',3)")
        last=self.db.execute('SELECT observed_pairs,observed_availability,gap_units,growth FROM store_weekly ORDER BY week_start DESC LIMIT 1').fetchone()
        self.assertEqual(last,(0,None,2,None))


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.root=Path(cls.temp.name)
        cls.source=cls.root/'source'
        generate(cls.source)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_seed_is_reproducible(self):
        other=self.root/'repeat'; generate(other)
        for name in ('stores','products','sales','inventory'):
            self.assertEqual((self.source/f'{name}.csv').read_bytes(),(other/f'{name}.csv').read_bytes())

    def test_rerun_does_not_duplicate_and_reconciles(self):
        db=self.root/'repeat.sqlite'
        first=load_database(self.source,db); second=load_database(self.source,db)
        self.assertEqual(first,second)
        self.assertEqual(second['rows']['sales'],25200)
        self.assertEqual(second['sales_units'],second['reconciled_weekly_units'])
        with sqlite3.connect(db) as connection:
            self.assertEqual(connection.execute('SELECT COUNT(*) FROM weekly_detail').fetchone()[0],3600)
            self.assertEqual(connection.execute("SELECT observed_pairs,observed_availability FROM store_weekly WHERE store_id='S015' ORDER BY week_start DESC LIMIT 1").fetchone(),(0,None))

    def test_invalid_input_preserves_valid_database(self):
        import shutil
        broken=self.root/'broken';shutil.copytree(self.source,broken,dirs_exist_ok=True)
        db=self.root/'protected.sqlite';load_database(self.source,db)
        before=hashlib.sha256(db.read_bytes()).hexdigest()
        path=broken/'sales.csv'
        text=path.read_text(encoding='utf-8'); lines=text.splitlines(); lines[1]=','.join(lines[1].split(',')[:-1])+',-1'
        path.write_text('\n'.join(lines)+'\n',encoding='utf-8')
        with self.assertRaises(sqlite3.IntegrityError):load_database(broken,db)
        self.assertEqual(before,hashlib.sha256(db.read_bytes()).hexdigest())

    def test_missing_sales_is_not_silently_imputed(self):
        import shutil
        broken=self.root/'missing';shutil.copytree(self.source,broken,dirs_exist_ok=True)
        path=broken/'sales.csv'; lines=path.read_text(encoding='utf-8').splitlines()
        path.write_text('\n'.join(lines[:-1])+'\n',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'Missing store-product-day'):
            load_database(broken,self.root/'missing.sqlite')


if __name__=='__main__':unittest.main()
