import copy, unittest
from historical import baseline,validate,report,load,ROOT
from registry import InvalidRegistry
class HistoricalTests(unittest.TestCase):
    def setUp(self): self.b=baseline(); self.r=load(ROOT/'historical_registry.json')
    def reject(self):
        with self.assertRaises(InvalidRegistry): validate(self.r,self.b)
    def test_seed(self):
        self.assertTrue(validate(self.r,self.b)); self.assertEqual(len(self.r['hardwalls']),11)
    def test_namespaced_identity(self):
        x=copy.deepcopy(self.r['hardwalls'][0]); x['namespace']='other'; x['key']='other/'+x['original_id']; self.r['hardwalls'].append(x); self.assertTrue(validate(self.r,self.b))
    def test_duplicate_key(self): self.r['hardwalls'].append(copy.deepcopy(self.r['hardwalls'][0])); self.reject()
    def test_bad_namespace(self): self.r['hardwalls'][0]['namespace']='other'; self.reject()
    def test_no_clearance(self): self.r['hardwalls'][0]['production_clearance']=True; self.reject()
    def test_no_operational_status(self): self.r['hardwalls'][0]['operational_status']='cleared'; self.reject()
    def test_no_merge(self): self.r['merge_decisions']=[{}]; self.reject()
    def test_no_provider(self): self.r['qualified_providers']=[{}]; self.reject()
    def test_missing_source(self): self.r['hardwalls'][0]['history'][0]['source_id']='missing'; self.reject()
    def test_bad_link(self): self.r['hardwalls'][0]['subsystem_links']=['missing']; self.reject()
    def test_missing_reserved(self): self.r['hardwalls'].pop(0); self.reject()
    def test_no_false_ceiling(self): self.r['sources'][0]['ceiling']='authenticated'; self.reject()
    def test_no_null(self): self.r['followup_leads'][0]['detail']=None; self.reject()
    def test_no_unknown_field(self): self.r['hardwalls'][0]['permission']=True; self.reject()
    def test_report_nonmerging(self):
        a=report(self.r,self.b); self.assertEqual(len(a),12); self.assertTrue(all(x['confirmed_equivalence_count']==0 and not x['production_clearance'] for x in a)); self.assertTrue(any(x['review_candidate'] for x in a))
    def test_baseline_candidate_preserved(self): self.assertEqual(len(self.b['requirements']),7)
if __name__=='__main__': unittest.main()
