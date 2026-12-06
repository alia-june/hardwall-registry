import copy
import unittest
import subsystem_registry as registry

class ConsolidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = registry.source_records()
        cls.expected = registry.consolidate(*cls.source)

    def contract(self, identity, result):
        return next(record for record in result['contracts'] if record['subsystem_id']==identity)

    def test_baseline(self):
        registry.verify_baseline()

    def test_record_conservation(self):
        self.assertEqual(len(self.expected['demands']),18)
        self.assertEqual(len({record['identity'] for record in self.expected['demands']}),18)
        self.assertEqual(self.expected['summary']['historical_count'],11)
        self.assertEqual(self.expected['summary']['candidate_requirement_count'],7)

    def test_membership_conservation(self):
        expected={(record['identity'],reference) for record in self.expected['demands'] for reference in record['subsystem_references']}
        actual={(reference,contract['subsystem_id']) for contract in self.expected['contracts'] for reference in contract['demand_references']}
        self.assertEqual(len(expected),35)
        self.assertEqual(actual,expected)
        self.assertEqual(sum(len(contract['demand_references']) for contract in self.expected['contracts']),35)

    def test_external(self):
        contract=self.contract('HWS-C004',self.expected)
        self.assertEqual(contract['designation'],'external-trust')
        self.assertEqual(contract['historical_name'],'independent-trust')
        self.assertEqual(contract['contract_status'],'EXTERNAL_DEPENDENCY_ONLY')
        self.assertEqual(contract['category_only_candidates'],[])
        self.assertEqual(contract['direct_candidate_links'],[])
        self.assertFalse(contract['implementation_admitted'])
        self.assertEqual(len(contract['demand_references']),8)

    def test_direct_matches(self):
        contract=self.contract('HWS-C010',self.expected)
        self.assertEqual(contract['direct_candidate_links'],[{'requirement':'discovery-validator/HWR-C001','candidates':['policy-archive-adapter','policy-verifier'],'status':'CANDIDATE_MATCH_NOT_QUALIFIED'}])
        self.assertEqual(len(contract['category_only_candidates']),12)
        self.assertEqual(self.expected['summary']['direct_requirement_link_count'],1)

    def test_no_category_promotion(self):
        contract=self.contract('HWS-C005',self.expected)
        self.assertEqual(contract['direct_candidate_links'],[])
        self.assertEqual(contract['category_only_candidates'],['ledger-transaction-glue','persistent-obligation-ledger'])

    def test_relationships_preserved(self):
        self.assertEqual(self.expected['relationships'],sorted(self.source[2]['relationships'],key=lambda record:record['id']))
        self.assertEqual(len(self.expected['relationships']),8)

    def test_cross_project_threshold(self):
        self.assertEqual(self.expected['summary']['cross_project_review_count'],8)
        for contract in self.expected['contracts']:
            self.assertEqual(contract['cross_project_review'],len(contract['namespaces'])>=2)
        self.assertFalse(self.contract('HWS-C006',self.expected)['cross_project_review'])

    def test_zero_demand_not_absence(self):
        contract=self.contract('HWS-C011',self.expected)
        self.assertEqual(contract['demand_references'],[])
        self.assertEqual(contract['contract_status'],'DRAFT_NOT_ADOPTED')

    def test_no_authority(self):
        for record in [self.expected]+self.expected['contracts']:
            self.assertEqual(record['authority'],'NONE_CONFERRED')
            self.assertIs(record['production_clearance'],False)
        for contract in self.expected['contracts']:
            self.assertEqual(contract['qualified_providers'],[])
            self.assertIs(contract['implementation_admitted'],False)
        for field in ('confirmed_equivalence_count','merged_nodes','qualified_provider_count','cleared_hardwalls'):
            self.assertEqual(self.expected['summary'][field],0)

    def test_reordered_inputs(self):
        candidate,historical,relations,inventory=copy.deepcopy(self.source)
        for records,fields in [(candidate,['requirements','subsystems','occurrences']),(historical,['hardwalls']),(relations,['relationships']),(inventory,['candidates','sources'])]:
            for field in fields: records[field].reverse()
        self.assertEqual(registry.consolidate(candidate,historical,relations,inventory),self.expected)

    def test_upstream_authority_injection(self):
        sources=copy.deepcopy(self.source)
        sources[3]['candidates'][0]['production_clearance']=True
        with self.assertRaises(ValueError): registry.consolidate(*sources)

    def test_upstream_relationship_injection(self):
        sources=copy.deepcopy(self.source)
        sources[2]['relationships'][0]['state']='confirmed'
        with self.assertRaises(ValueError): registry.consolidate(*sources)

    def test_projection_exactness(self):
        self.assertEqual(registry.validate_projection(self.expected,self.source),self.expected)
        for change in ('drop_demand','grant_clearance','false_count','boolean_count','qualify_provider','erase_external','merge_nodes','change_scope','unknown_field'):
            with self.subTest(change=change):
                projection=copy.deepcopy(self.expected)
                if change=='drop_demand': projection['demands'].pop()
                elif change=='grant_clearance': projection['production_clearance']=True
                elif change=='false_count': projection['summary']['demand_count']=19
                elif change=='boolean_count': projection['summary']['direct_requirement_link_count']=True
                elif change=='qualify_provider': projection['contracts'][0]['qualified_providers']=['fake-provider']
                elif change=='erase_external': projection['external_dependencies']=[]
                elif change=='merge_nodes': projection['summary']['merged_nodes']=1
                elif change=='change_scope': projection['contracts'][0]['draft_scope']='unlimited authority'
                else: projection['unknown_field']='unexpected'
                with self.assertRaises(ValueError): registry.validate_projection(projection,self.source)

if __name__=='__main__': unittest.main(verbosity=2)
