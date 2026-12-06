"""R07: report contradictory and stale claims without deriving authority."""
import pathlib
import sys
from collections import defaultdict
import baseline_guard as guard

BASE_DIRECTORY = pathlib.Path(__file__).resolve().parent

def open_context():
    guard.verify_baseline()
    # Only import retained source after local byte verification. Trusted interpreter required.
    sys.path.insert(0, str(BASE_DIRECTORY / 'prior'))
    import decision_registry as engine
    guard.require(pathlib.Path(engine.__file__).resolve() == BASE_DIRECTORY / 'prior/decision_registry.py', 'module origin')
    return engine, engine.baseline_context()

def review_claims(records, engine):
    by_identity = {record['record_id']: record for record in records}
    withdrawn = {record['related_record'] for record in records if record['record_kind'] == 'WITHDRAWAL_CLAIM'}
    latest_qualification = {}
    qualification_groups = defaultdict(list)
    decision_groups = defaultdict(list)
    for record in records:
        subject_key = (engine.digest(record['subject']), record['evidence']['source_kind'])
        if record['record_kind'] == 'QUALIFICATION_CLAIM':
            latest_qualification[subject_key + (record['issuer'],)] = record['record_id']
            qualification_groups[subject_key].append(record)
        elif record['record_kind'] == 'DECISION_CLAIM':
            decision_groups[subject_key].append(record)
    stale = []
    for group in decision_groups.values():
        for record in group:
            prior = by_identity[record['related_record']]
            key = (engine.digest(prior['subject']), prior['evidence']['source_kind'], prior['issuer'])
            if prior['record_id'] in withdrawn or latest_qualification[key] != prior['record_id']:
                stale.append(record['record_id'])
    conflicts = []
    for kind, groups in [('QUALIFICATION', qualification_groups), ('DECISION', decision_groups)]:
        for key, group in sorted(groups.items()):
            active = [record for record in group if record['record_id'] not in withdrawn]
            if kind == 'QUALIFICATION':
                active = [record for record in active if latest_qualification[key + (record['issuer'],)] == record['record_id']]
            else:
                active = [record for record in active if record['record_id'] not in stale]
            if len({record['disposition'] for record in active}) > 1:
                conflicts.append(dict(claim_family=kind, subject_sha256=key[0], evidence_class=key[1], record_ids=sorted(record['record_id'] for record in active)))
    return dict(stale_support_decisions=sorted(stale), withdrawn_records=sorted(withdrawn), contradictory_claim_groups=conflicts)

def compose(ledger_bytes, expected_head='SENTINEL_NO_REFERENCE'):
    engine, context = open_context()
    from capability_registry import decode
    ledger = decode(ledger_bytes)
    result = engine.validate(ledger, context, expected_head)
    guard.require(result['authority']=='NONE_CONFERRED' and result['production_clearance'] is False and type(result['qualified_provider_count']) is int and result['qualified_provider_count']==0 and type(result['cleared_hardwalls']) is int and result['cleared_hardwalls']==0 and result['external_head_authenticated'] is False and result['external_trust_status']=='EXTERNAL_INTERFACE_UNAVAILABLE', 'upstream authority escalation')
    projection, inventory = context
    return dict(schema_version='0.8.0', posture='accounting_only', authority='NONE_CONFERRED', production_clearance=False, qualified_provider_count=0, cleared_hardwalls=0, external_trust_status='EXTERNAL_INTERFACE_UNAVAILABLE', external_head_authenticated=False, head_comparison='NOT_REQUESTED' if expected_head==engine.UNBOUND else 'MATCHED_SUPPLIED_PIN', head_sha256=result['head_sha256'], record_count=result['record_count'], requirement_count=projection['summary']['demand_count'], subsystem_count=len(projection['contracts']), capability_candidate_count=len(inventory['candidates']), implementation_pin_count=len({record['implementation_blob'] for record in inventory['candidates'] if record['implementation_blob']!='SENTINEL_SOURCE_NOT_PINNED'}), independent_provider_count=0, dataset_scope='SYNTHETIC_REQUIREMENTS_PUBLIC_CAPABILITY_CATALOG', **review_claims(ledger['records'],engine))
