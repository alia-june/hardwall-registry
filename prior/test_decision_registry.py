import base64
import copy
import hashlib
import unittest
import decision_registry as engine


def subject(context, candidate='policy-verifier', environment='Linux Python fixture', scope='Offline captured evidence only'):
    key=('discovery-validator/HWR-C001',candidate,'HWS-C010')
    blob, requirement, descriptor=engine.subject_index(context)[key]
    return dict(requirement=key[0],candidate=key[1],subsystem=key[2],implementation_blob=blob,requirement_sha256=requirement,candidate_sha256=descriptor,environment=environment,scope=scope)


def append(ledger, subject_record, kind='QUALIFICATION_CLAIM', disposition='PASS_REPORTED', related=engine.UNBOUND, issuer='fixture-observer', source_kind='SYNTHETIC_FIXTURE'):
    raw=b'SYNTHETIC TEST CLAIM ONLY'
    record=dict(record_id=f'record-{len(ledger["records"])+1:04}',sequence=len(ledger['records'])+1,previous_sha256=ledger['records'][-1]['record_sha256'] if ledger['records'] else engine.GENESIS,subject=copy.deepcopy(subject_record),issuer=issuer,record_kind=kind,disposition=disposition,evidence=dict(source_kind=source_kind,bytes_base64=base64.b64encode(raw).decode(),sha256=hashlib.sha256(raw).hexdigest()),related_record=related,**engine.POSTURE)
    record['record_sha256']=engine.digest(record); ledger['records'].append(record); return record


def reseal(ledger):
    previous=engine.GENESIS
    for record in ledger['records']:
        record['previous_sha256']=previous
        record['record_sha256']=engine.digest({field:value for field,value in record.items() if field!='record_sha256'})
        previous=record['record_sha256']


class DecisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.context=engine.baseline_context()

    def setUp(self):
        self.ledger=engine.empty_ledger(self.context)
        self.subject=subject(self.context)

    def check(self):
        return engine.validate(self.ledger,self.context)

    def refuses(self):
        with self.assertRaises(ValueError): self.check()

    def test_empty_actual(self):
        self.assertEqual(self.check()['record_count'],0)
        self.assertEqual(len(engine.subject_index(self.context)),2)

    def test_positive_non_authorizing(self):
        first=append(self.ledger,self.subject)
        append(self.ledger,self.subject,'DECISION_CLAIM','ACCEPTANCE_REPORTED',first['record_id'],issuer='fixture-reviewer')
        result=self.check()
        self.assertEqual(result['record_count'],2)
        self.assertEqual(result['qualified_provider_count'],0)
        self.assertEqual(result['cleared_hardwalls'],0)
        self.assertFalse(result['production_clearance'])
        self.assertFalse(result['external_head_authenticated'])

    def test_authority(self):
        record=append(self.ledger,self.subject); record['production_clearance']=True; reseal(self.ledger); self.refuses()

    def test_snapshot(self):
        self.ledger['snapshot_sha256']='0'*64; self.refuses()

    def test_category_only(self):
        self.subject['candidate']='archive-verifier'; append(self.ledger,self.subject); self.refuses()

    def test_external_boundary(self):
        self.subject['subsystem']='HWS-C004'; append(self.ledger,self.subject); self.refuses()

    def test_wrong_blob(self):
        self.subject['implementation_blob']='0'*40; append(self.ledger,self.subject); self.refuses()

    def test_wrong_requirement_pin(self):
        self.subject['requirement_sha256']='0'*64; append(self.ledger,self.subject); self.refuses()

    def test_wrong_candidate_pin(self):
        self.subject['candidate_sha256']='0'*64; append(self.ledger,self.subject); self.refuses()

    def test_evidence_digest(self):
        record=append(self.ledger,self.subject); record['evidence']['sha256']='0'*64; reseal(self.ledger); self.refuses()

    def test_invalid_encoding(self):
        record=append(self.ledger,self.subject); record['evidence']['bytes_base64']='!!!!'; reseal(self.ledger); self.refuses()

    def test_record_digest(self):
        record=append(self.ledger,self.subject); record['record_sha256']='0'*64; self.refuses()

    def test_sequence_type(self):
        record=append(self.ledger,self.subject); record['sequence']=True; reseal(self.ledger); self.refuses()

    def test_duplicate_identity(self):
        first=append(self.ledger,self.subject); second=append(self.ledger,self.subject); second['record_id']=first['record_id']; reseal(self.ledger); self.refuses()

    def test_scope_substitution(self):
        first=append(self.ledger,self.subject); other=subject(self.context,scope='Live operational evidence'); append(self.ledger,other,'DECISION_CLAIM','ACCEPTANCE_REPORTED',first['record_id']); self.refuses()

    def test_environment_substitution(self):
        first=append(self.ledger,self.subject); other=subject(self.context,environment='Native Windows fixture'); append(self.ledger,other,'DECISION_CLAIM','ACCEPTANCE_REPORTED',first['record_id']); self.refuses()

    def test_candidate_substitution(self):
        first=append(self.ledger,self.subject); append(self.ledger,subject(self.context,'policy-archive-adapter'),'DECISION_CLAIM','ACCEPTANCE_REPORTED',first['record_id']); self.refuses()

    def test_failed_acceptance(self):
        first=append(self.ledger,self.subject,disposition='FAIL_REPORTED'); append(self.ledger,self.subject,'DECISION_CLAIM','ACCEPTANCE_REPORTED',first['record_id']); self.refuses()

    def test_synthetic_promoted(self):
        first=append(self.ledger,self.subject); append(self.ledger,self.subject,'DECISION_CLAIM','ACCEPTANCE_REPORTED',first['record_id'],source_kind='SUPPLIED_UNAUTHENTICATED_CLAIM'); self.refuses()

    def test_withdrawal(self):
        first=append(self.ledger,self.subject); append(self.ledger,self.subject,'WITHDRAWAL_CLAIM','WITHDRAWAL_REPORTED',first['record_id']); self.assertEqual(self.check()['record_count'],2); append(self.ledger,self.subject,'DECISION_CLAIM','ACCEPTANCE_REPORTED',first['record_id']); self.refuses()

    def test_cross_issuer_withdrawal(self):
        first=append(self.ledger,self.subject); append(self.ledger,self.subject,'WITHDRAWAL_CLAIM','WITHDRAWAL_REPORTED',first['record_id'],issuer='other-issuer'); self.refuses()

    def test_duplicate_decision(self):
        first=append(self.ledger,self.subject); append(self.ledger,self.subject,'DECISION_CLAIM','ACCEPTANCE_REPORTED',first['record_id']); append(self.ledger,self.subject,'DECISION_CLAIM','HOLD_REPORTED',first['record_id']); self.refuses()

    def test_head_pin(self):
        first=append(self.ledger,self.subject); pin=first['record_sha256']; self.assertEqual(engine.validate(self.ledger,self.context,pin)['head_sha256'],pin); self.ledger['records'].clear(); self.assertEqual(self.check()['record_count'],0)
        with self.assertRaises(ValueError): engine.validate(self.ledger,self.context,pin)

    def test_coherent_fabrication_limit(self):
        append(self.ledger,self.subject,source_kind='SUPPLIED_UNAUTHENTICATED_CLAIM',issuer='invented-observer'); result=self.check(); self.assertEqual(result['record_count'],1); self.assertEqual(result['qualified_provider_count'],0); self.assertFalse(result['external_head_authenticated'])

    def test_unknown_field(self):
        record=append(self.ledger,self.subject); record['clearance_token']='fictional'; reseal(self.ledger); self.refuses()

    def test_evidence_ceiling(self):
        record=append(self.ledger,self.subject); raw=b'x'*8193; record['evidence']['bytes_base64']=base64.b64encode(raw).decode(); record['evidence']['sha256']=hashlib.sha256(raw).hexdigest(); reseal(self.ledger); self.refuses()


if __name__=='__main__': unittest.main(verbosity=2)
