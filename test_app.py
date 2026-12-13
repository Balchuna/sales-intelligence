import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from app import ROOT, add, change, connect, import_csv, setup, snapshot
from example import generate


class SalesTest(unittest.TestCase):
    def setUp(self):
        self.db = connect(':memory:')
        self.addCleanup(self.db.close)
        setup(self.db)
        self.oid = add(self.db, dict(empresa='Teste', cidade='São Paulo-SP'))
        self.db.commit()

    def event(self, action, day='2025-03-01', **props):
        version = self.db.execute('SELECT version FROM opportunities WHERE id=?',(self.oid,)).fetchone()[0]
        with self.db:
            change(self.db, dict(action=action, day=day, id=self.oid, version=version,
                                 channel='E-mail', **props))

    def reach(self):
        self.event('Pronto')
        self.event('Contato')

    def report(self, day='2025-03-30'):
        return snapshot(self.db,day)['channels']

    def test_no_contact(self):
        self.assertEqual(self.report(),[])
        with self.assertRaises(ValueError):
            self.event('Contato')
        self.event('Não contatar')
        with self.assertRaises(ValueError):
            self.event('Contato')

    def test_repeat_contact_no_reply_zero_hours(self):
        self.reach()
        self.event('Contato')
        c = self.report()[0]
        self.assertEqual((c['companies'],c['replies'],c['hourly'],c['median_days']),(1,0,None,None))

    def test_versions_and_partial_receipts(self):
        self.event('Tempo','2025-02-28',kind='Prospecção',minutes=15)
        self.reach()
        self.event('Resposta')
        self.event('Proposta',amount=10000)
        self.event('Proposta',amount=20000)
        self.event('Aceite')
        self.event('Pagamento','2025-03-03',amount=6000)
        self.event('Pagamento','2025-03-04',amount=4000)
        self.event('Tempo',kind='Entrega',minutes=30)
        self.event('Tempo',kind='Retrabalho',minutes=15)
        c = self.report()[0]
        self.assertEqual((c['quotes'],c['wins'],c['minutes'],c['hourly'],c['median_days']),(1,1,60,10000,2))
        row = snapshot(self.db)['rows'][0]
        self.assertEqual((row['versions'],row['booked'],row['paid']),(2,20000,10000))
        with self.assertRaises(ValueError):
            self.event('Pagamento',amount=10001)

    def test_window(self):
        self.reach()
        self.assertEqual(self.report('2025-03-29'),[])
        self.event('Resposta','2025-03-31')
        self.assertEqual(self.report('2025-04-15')[0]['replies'],0)

    def test_lost_quote(self):
        self.reach()
        self.event('Proposta',amount=10000)
        self.event('Perdido')
        with self.assertRaises(ValueError):
            self.event('Aceite')
        self.assertEqual(self.report()[0]['wins'],0)

    def test_import_preserves_existing(self):
        with TemporaryDirectory() as tmp:
            file=Path(tmp)/'input.csv'
            file.write_text('empresa;cidade\nTeste;Sao Paulo\nNovo;Cidade\n',encoding='utf-8-sig')
            self.assertEqual(import_csv(self.db,file),(1,1))
            self.assertEqual(import_csv(self.db,file),(0,2))

    def test_stale_form(self):
        self.event('Nota',note='primeira')
        with self.assertRaises(ValueError):
            with self.db:
                change(self.db,dict(action='Nota',note='antiga',id=self.oid,version=0))
        self.assertEqual(len(snapshot(self.db)['rows'][0]['history']),1)

    def test_public_data_reproducible(self):
        self.assertEqual(json.loads((ROOT/'docs/example.json').read_text(encoding='utf-8')),generate())


if __name__=='__main__':
    unittest.main()
