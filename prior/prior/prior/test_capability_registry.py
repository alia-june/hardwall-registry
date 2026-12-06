import copy
import json
import unittest
import capability_registry as registry
from pathlib import Path

class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.inventory=registry.load(Path(__file__).parent/'capability_inventory.json')
    def test_baseline(self):
        result=registry.report(self.inventory)
        self.assertEqual(result['candidate_count'],26)
        self.assertEqual(result['recorded_implementation_blob_count'],5)
        self.assertEqual(result['local_blob_matches'],2)
        self.assertEqual(result['qualified_provider_count'],0)
    def test_field_deletion_and_injection(self):
        for path in [(),('sources',0),('candidates',0),('external_dependencies',0)]:
            original=self.inventory
            for part in path: original=original[part]
            for field in list(original)+['unapproved_field']:
                mutated=copy.deepcopy(self.inventory); target=mutated
                for part in path: target=target[part]
                if field in target: del target[field]
                else: target[field]='injected'
                with self.subTest(path=path,field=field), self.assertRaises(registry.Refused): registry.validate(mutated)
    def test_authority(self):
        for target in (self.inventory,self.inventory['candidates'][0]):
            for value in [True,1,'false',[],{}]:
                target['production_clearance']=value
                with self.assertRaises(registry.Refused): registry.validate(self.inventory)
            target['production_clearance']=False
            target['authority']='OPERATIONAL'
            with self.assertRaises(registry.Refused): registry.validate(self.inventory)
            target['authority']='NONE_CONFERRED'
    def test_duplicate_identities(self):
        for field in ('sources','candidates'):
            mutated=copy.deepcopy(self.inventory); mutated[field].append(copy.deepcopy(mutated[field][0]))
            with self.assertRaises(registry.Refused): registry.validate(mutated)
    def test_external_dependency(self):
        self.inventory['external_dependencies'][0]['provider']='self-issued'
        with self.assertRaises(registry.Refused): registry.validate(self.inventory)
    def test_external_candidate_forbidden(self):
        self.inventory['candidates'][0]['subsystem_candidates'].append('HWS-C004')
        with self.assertRaises(registry.Refused): registry.validate(self.inventory)
    def test_false_admission(self):
        self.inventory['candidates'][0]['status']='QUALIFIED'
        with self.assertRaises(registry.Refused): registry.validate(self.inventory)
    def test_unbound_source(self):
        self.inventory['candidates'][0]['source_id']='unknown-source'
        with self.assertRaises(registry.Refused): registry.validate(self.inventory)
    def test_source_scope(self):
        for suffix in ('../README.md','other?ref=main','%2e%2e/file'):
            self.inventory['sources'][0]['locator']=registry.ROOT_URL+suffix
            with self.assertRaises(registry.Refused): registry.validate(self.inventory)
    def test_local_pin_mismatch(self):
        candidate=next(item for item in self.inventory['candidates'] if item['local_member']!='SENTINEL_NOT_COMPARED')
        candidate['implementation_blob']='a'*40
        with self.assertRaises(registry.Refused): registry.validate(self.inventory)
    def test_local_member_substitution(self):
        candidate=next(item for item in self.inventory['candidates'] if item['local_member']!='SENTINEL_NOT_COMPARED')
        candidate['candidate_id']='substitute-tool'
        with self.assertRaises(registry.Refused): registry.validate(self.inventory)
    def test_identical_pin_not_distinct(self):
        duplicate=copy.deepcopy(self.inventory['candidates'][0]); duplicate['candidate_id']='second-wrapper'
        self.inventory['candidates'].append(duplicate)
        self.assertEqual(registry.report(self.inventory)['recorded_implementation_blob_count'],5)
    def test_order_independence(self):
        expected=registry.report(self.inventory); self.inventory['candidates'].reverse(); self.inventory['sources'].reverse()
        self.assertEqual(expected,registry.report(self.inventory))
    def test_unknown_or_duplicate_links(self):
        for values in (['HWR-C999'],['HWR-C001','HWR-C001'],[{}],['HWR-C002']):
            self.inventory['candidates'][0]['requirement_links']=values
            with self.assertRaises(registry.Refused): registry.validate(self.inventory)
    def test_parser(self):
        for raw in (b'{"field":1,"field":2}',b'{"field":NaN}',b'['*49+b']'*49,b' '*2097153):
            with self.assertRaises(registry.Rejected): registry.decode(raw)
    def test_resource_ceiling(self):
        self.inventory['candidates'] *= 10
        with self.assertRaises(registry.Refused): registry.validate(self.inventory)
    def test_negative_capability(self):
        # Documentation strings are claims, not independently authenticated facts.
        self.inventory['candidates'][0]['capability']='fabricated but structurally valid claim'
        self.assertEqual(registry.report(self.inventory)['qualified_provider_count'],0)

if __name__=='__main__': unittest.main(verbosity=2)
