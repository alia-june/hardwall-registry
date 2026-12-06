import json, pathlib, shutil, subprocess, sys, tempfile, unittest
from unittest.mock import patch
import baseline_guard as guard
import composition_registry as composition

class CompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine, cls.context = composition.open_context()
        import test_decision_registry as fixtures
        cls.fixtures = fixtures
    def setUp(self):
        self.ledger=self.engine.empty_ledger(self.context)
        self.subject=self.fixtures.subject(self.context)
    def report(self, expected='SENTINEL_NO_REFERENCE'):
        return composition.compose(json.dumps(self.ledger).encode(),expected)
    def qualify(self, **kwargs):
        return self.fixtures.append(self.ledger,self.subject,**kwargs)
    def decide(self, prior, disposition='ACCEPTANCE_REPORTED', issuer='fixture-reviewer'):
        return self.qualify(kind='DECISION_CLAIM',disposition=disposition,related=prior['record_id'],issuer=issuer)
    def test_actual(self):
        report=self.report()
        self.assertEqual((report['requirement_count'],report['subsystem_count'],report['capability_candidate_count'],report['record_count']),(18,12,26,0))
        self.assertEqual(report['implementation_pin_count'],5)
        self.assertEqual(report['independent_provider_count'],0)
        self.assertEqual(report['external_trust_status'],'EXTERNAL_INTERFACE_UNAVAILABLE')
    def test_contradictory_qualification(self):
        first=self.qualify(); second=self.qualify(disposition='FAIL_REPORTED',issuer='other-observer')
        groups=self.report()['contradictory_claim_groups']; self.assertEqual(len(groups),1); self.assertEqual(groups[0]['record_ids'],[first['record_id'],second['record_id']])
    def test_contradictory_decisions(self):
        first=self.qualify(); self.decide(first); self.decide(first,'REFUSAL_REPORTED','other-reviewer')
        self.assertEqual(self.report()['contradictory_claim_groups'][0]['claim_family'],'DECISION')
    def test_stale_support(self):
        first=self.qualify(); second=self.decide(first); self.qualify(disposition='FAIL_REPORTED')
        self.assertEqual(self.report()['stale_support_decisions'],[second['record_id']])
    def test_withdrawn_support(self):
        first=self.qualify(); second=self.decide(first); self.qualify(kind='WITHDRAWAL_CLAIM',disposition='WITHDRAWAL_REPORTED',related=first['record_id'])
        report=self.report(); self.assertEqual(report['stale_support_decisions'],[second['record_id']]); self.assertEqual(report['withdrawn_records'],[first['record_id']])
    def test_separate_evidence_class(self):
        self.qualify(); self.qualify(disposition='FAIL_REPORTED',source_kind='SUPPLIED_UNAUTHENTICATED_CLAIM',issuer='other-observer')
        self.assertEqual(self.report()['contradictory_claim_groups'],[])
    def test_acceptance_non_authorizing(self):
        first=self.qualify(); self.decide(first); report=self.report()
        self.assertEqual((report['qualified_provider_count'],report['cleared_hardwalls'],report['independent_provider_count']),(0,0,0)); self.assertIs(report['production_clearance'],False)
    def test_upstream_escalation(self):
        actual=self.engine.validate(self.ledger,self.context)
        for field,value in [('authority','ROOT_GRANTED'),('production_clearance',True),('qualified_provider_count',False),('cleared_hardwalls',1),('external_head_authenticated',True),('external_trust_status','INTERNAL_PROVIDER')]:
            with self.subTest(field=field),patch.object(self.engine,'validate',return_value=dict(actual,**{field:value})):
                with self.assertRaises(ValueError): self.report()
    def test_pin_and_truncation(self):
        first=self.qualify(); self.assertEqual(self.report(first['record_sha256'])['head_comparison'],'MATCHED_SUPPLIED_PIN'); self.ledger['records'].clear()
        with self.assertRaises(ValueError): self.report(first['record_sha256'])
        self.assertEqual(self.report()['head_comparison'],'NOT_REQUESTED')
    def test_snapshot_substitution(self):
        self.ledger['snapshot_sha256']='0'*64
        with self.assertRaises(ValueError): self.report()
    def test_cross_scope(self):
        first=self.qualify(); self.subject['scope']='Different fixture scope'; self.decide(first)
        with self.assertRaises(ValueError): self.report()
    def test_duplicate_json(self):
        with self.assertRaises(ValueError): composition.compose(b'{"records":[],"records":[]}')
    def test_coherent_fabrication_limit(self):
        self.qualify(source_kind='SUPPLIED_UNAUTHENTICATED_CLAIM',issuer='fictional-issuer')
        report=self.report(); self.assertEqual(report['record_count'],1); self.assertIs(report['external_head_authenticated'],False); self.assertEqual(report['qualified_provider_count'],0)

class BoundaryTests(unittest.TestCase):
    def test_pinned_baseline(self):
        self.assertEqual(guard.verify_baseline(),guard.MANIFEST_SHA256)
    def test_baseline_mutations(self):
        for mutation in ('source','manifest','coherent','missing','extra','symlink'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as temporary:
                target=pathlib.Path(temporary); shutil.copytree(guard.BASE_DIRECTORY/'prior',target/'prior'); shutil.copy2(guard.BASE_DIRECTORY/'BASELINE.json',target/'BASELINE.json')
                member=target/'prior/decision_registry.py'
                if mutation in ('source','coherent'): member.write_bytes(member.read_bytes()+b'\n# altered\n')
                if mutation in ('manifest','coherent'):
                    import hashlib
                    manifest=json.loads((target/'BASELINE.json').read_bytes()); manifest['decision_registry.py']=hashlib.sha256(member.read_bytes()).hexdigest(); (target/'BASELINE.json').write_text(json.dumps(manifest))
                if mutation=='missing': member.unlink()
                if mutation=='extra': (target/'prior/unexpected.py').write_text('pass')
                if mutation=='symlink': member.unlink(); member.symlink_to(guard.BASE_DIRECTORY/'prior/decision_registry.py')
                with self.assertRaises((ValueError,OSError)): guard.verify_baseline(target)
    def test_preimport_refusal(self):
        with tempfile.TemporaryDirectory() as temporary:
            target=pathlib.Path(temporary); shutil.copytree(guard.BASE_DIRECTORY/'prior',target/'prior'); shutil.copy2(guard.BASE_DIRECTORY/'BASELINE.json',target/'BASELINE.json')
            for name in ('baseline_guard.py','composition_registry.py','registry_cli.py'): shutil.copy2(guard.BASE_DIRECTORY/name,target/name)
            (target/'prior/decision_registry.py').write_text('raise RuntimeError("UNEXPECTED_IMPORT")\n')
            outcome=subprocess.run([sys.executable,'-B',str(target/'registry_cli.py')],capture_output=True,timeout=10)
            self.assertEqual(outcome.returncode,2); self.assertEqual(json.loads(outcome.stderr)['status'],'REFUSED'); self.assertEqual(outcome.stdout,b'')
    def test_cli(self):
        with tempfile.TemporaryDirectory() as temporary:
            fixture=pathlib.Path(temporary)/'fixture.json'; fixture.write_bytes(b'{"malformed":true}')
            for arguments,expected in [([],0),(['--expected-head','0'*64],2),(['--ledger',str(fixture)],2)]:
                result=subprocess.run([sys.executable,'-B',str(guard.BASE_DIRECTORY/'registry_cli.py'),*arguments],capture_output=True,timeout=10)
                self.assertEqual(result.returncode,expected)
                receipt=json.loads(result.stdout if expected==0 else result.stderr); self.assertIs(receipt['production_clearance'],False)
                if expected: self.assertEqual(result.stdout,b'')

if __name__=='__main__': unittest.main(verbosity=2)
