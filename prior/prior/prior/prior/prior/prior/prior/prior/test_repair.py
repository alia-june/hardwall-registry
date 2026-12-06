"""Supplemental checks for repaired contracts, not changes to the original hammer plan."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent/'repaired'))
import relationships as rel
import historical as hist
import registry as reg

class RepairTests(unittest.TestCase):
    def setUp(self):
        self.b,self.h=rel.inputs()
        self.r=reg.load(rel.ROOT/'relationships.json')
    def test_wrong_roots(self):
        for value in ([],{},1,True,'bad',None):
            for call in (lambda:reg.validate(value),lambda:hist.validate(value,self.b),lambda:rel.validate(value,self.b,self.h)):
                with self.subTest(value=value,call=call), self.assertRaises(reg.InvalidRegistry): call()
    def test_nested_wrong_members(self):
        for key in ('reserved_identifiers','subsystems','requirements','occurrences'):
            for value in (1,[],None,'bad'):
                b=copy.deepcopy(self.b); b[key].append(value)
                with self.subTest(key=key,value=value),self.assertRaises(reg.InvalidRegistry): reg.validate(b)
        for key in ('sources','hardwalls','followup_leads'):
            h=copy.deepcopy(self.h); h[key].append([])
            with self.subTest(key=key), self.assertRaises(reg.InvalidRegistry): hist.validate(h,self.b)
    def test_upstream_candidate_rejected(self):
        b=copy.deepcopy(self.b); b['authority']='ROOT'
        with self.assertRaises(reg.InvalidRegistry): hist.validate(self.h,b)
        with self.assertRaises(reg.InvalidRegistry): rel.validate(self.r,b,self.h)
    def test_upstream_historical_rejected(self):
        h=copy.deepcopy(self.h); h['hardwalls'][0]['production_clearance']=True
        with self.assertRaises(reg.InvalidRegistry): rel.validate(self.r,self.b,h)
    def test_nonfinite_overflow(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'input.json'
            for raw in ('1e999','-1e999','{"n":1e999}'):
                p.write_text(raw)
                with self.subTest(raw=raw),self.assertRaises(reg.InvalidRegistry): reg.load(p)
    def test_finite_float(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'input.json';p.write_text('{"n":1e2}')
            self.assertEqual(reg.load(p),{'n':100.0})
    def test_invalid_source_digest(self):
        self.b['source']['sha256']='z'*64
        with self.assertRaises(reg.InvalidRegistry): reg.validate(self.b)
    def test_historical_nonstring_condition(self):
        self.h['hardwalls'][0]['reported_conditions']=[{}]
        with self.assertRaises(reg.InvalidRegistry): hist.validate(self.h,self.b)
    def test_candidate_nonstring_condition(self):
        self.b['requirements'][0]['unresolved_conditions']=[False]
        with self.assertRaises(reg.InvalidRegistry): reg.validate(self.b)
if __name__=='__main__': unittest.main()
