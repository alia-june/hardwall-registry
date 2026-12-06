import copy
import unittest
from relationships import ROOT, inputs, load, validate, report, cycles, nodes
from registry import InvalidRegistry

class RelationshipTests(unittest.TestCase):
    def setUp(self):
        self.b,self.h=inputs(); self.r=load(ROOT/'relationships.json'); self.e=self.r['relationships'][0]
    def reject(self):
        with self.assertRaises(InvalidRegistry): validate(self.r,self.b,self.h)
    def add(self,kind,reverse=False):
        e=copy.deepcopy(self.e); e['id']='HWL-C%03d'%(len(self.r['relationships'])+1); e['kind']=kind
        if reverse:
            e['left'],e['right']=e['right'],e['left']; e['left_exclusions'],e['right_exclusions']=e['right_exclusions'],e['left_exclusions']
        self.r['relationships'].append(e); return e
    def test_seed(self):
        self.assertTrue(validate(self.r,self.b,self.h)); self.assertEqual(len(nodes(self.b,self.h)),18); self.assertEqual(len(self.r['relationships']),8)
    def test_report(self):
        x=report(self.r,self.b,self.h); self.assertEqual(x['counts']['OVERLAPS'],5); self.assertEqual(x['counts']['UNRESOLVED'],3); self.assertEqual(x['cross_namespace_candidates'],6)
    def test_duplicate_id(self): self.r['relationships'].append(copy.deepcopy(self.e)); self.reject()
    def test_duplicate_signature(self): self.add(self.e['kind']); self.reject()
    def test_reverse_symmetric(self): self.e['left'],self.e['right']=self.e['right'],self.e['left']; self.reject()
    def test_self(self): self.e['right']=self.e['left']; self.reject()
    def test_unknown_node(self): self.e['right']='unknown'; self.reject()
    def test_unknown_kind(self): self.e['kind']='CLEARS'; self.reject()
    def test_unbound_evidence(self): self.e['evidence'][0]['source_id']='HRS-005'; self.reject()
    def test_missing_evidence(self): self.e['evidence'].pop(); self.reject()
    def test_duplicate_evidence(self): self.e['evidence'].append(copy.deepcopy(self.e['evidence'][0])); self.reject()
    def test_unknown_evidence_endpoint(self): self.e['evidence'][0]['endpoint']='unknown'; self.reject()
    def test_missing_locator(self): self.e['evidence'][0]['locator']=''; self.reject()
    def test_missing_scope(self): self.e['shared_scope']=''; self.reject()
    def test_null_scope(self): self.e['shared_scope']=None; self.reject()
    def test_wrong_list_type(self): self.r['relationships']={}; self.reject()
    def test_extra_field(self): self.e['merge']=True; self.reject()
    def test_confirmed(self): self.e['state']='confirmed'; self.reject()
    def test_root_clearance(self): self.r['production_clearance']=True; self.reject()
    def test_edge_clearance(self): self.e['production_clearance']=True; self.reject()
    def test_integer_false(self): self.e['production_clearance']=0; self.reject()
    def test_edge_authority(self): self.e['authority']='ROOT'; self.reject()
    def test_candidate_equivalence_never_merges(self):
        self.add('EQUIVALENT'); x=report(self.r,self.b,self.h); self.assertEqual(x['confirmed_equivalence_count'],0); self.assertEqual(x['merged_nodes'],0); self.assertFalse(x['production_clearance'])
    def test_contradiction_review(self):
        self.add('CONTRADICTS'); x=report(self.r,self.b,self.h); self.assertIn('CONTRADICTION_REVIEW',x['pair_review'][0]['flags'])
    def test_equivalence_tension(self):
        self.add('EQUIVALENT'); self.add('DISPARATE'); x=report(self.r,self.b,self.h); self.assertIn('EQUIVALENCE_TENSION_REVIEW',x['pair_review'][0]['flags'])
    def test_mutual_containment(self):
        self.add('CONTAINS'); self.add('CONTAINS',True); x=report(self.r,self.b,self.h); self.assertEqual(len(x['containment_cycle_nodes']),2); self.assertIn('MUTUAL_CONTAINMENT_REVIEW',x['pair_review'][0]['flags'])
    def test_dependency_cycle(self):
        self.add('DEPENDS_ON'); self.add('DEPENDS_ON',True); x=report(self.r,self.b,self.h); self.assertEqual(len(x['dependency_cycle_nodes']),2); self.assertFalse(x['containment_cycle_nodes'])
    def test_no_mixed_edge_cycle(self):
        self.add('DEPENDS_ON'); self.add('CONTAINS',True); x=report(self.r,self.b,self.h); self.assertFalse(x['dependency_cycle_nodes']); self.assertFalse(x['containment_cycle_nodes'])
    def test_cycles_only_members(self): self.assertEqual(cycles([('a','b'),('b','c'),('c','b'),('c','d')]),['b','c'])
    def test_deterministic_report(self):
        x=report(self.r,self.b,self.h); self.r['relationships'].reverse(); self.assertEqual(x,report(self.r,self.b,self.h))
if __name__=='__main__': unittest.main()
