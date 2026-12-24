from scripts.insecurity import OUT,merge
import json
import unittest
class Survey(unittest.TestCase):
    def test_preserve(self):
        data=json.loads(OUT.read_text())
        old=data['editions'][0]
        self.assertGreaterEqual(len(old['cells']),14280)
        book={'editions':[old]}
        merge(book,old,'1')
        self.assertEqual(len(book['editions']),1)
        merge(book,dict(old,sha256='new'),'2')
        self.assertEqual(len(book['editions']),2)
        self.assertRaises(ValueError,merge,book,dict(old,years=['2024']),'3')
