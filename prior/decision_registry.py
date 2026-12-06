"""R06: read-only accounting of externally attributed claims, never admission."""
import base64
import binascii
import hashlib
import json
import pathlib
import re
import sys

BASE_DIRECTORY = pathlib.Path(__file__).resolve().parent
PRIOR_DIRECTORY = BASE_DIRECTORY / 'prior'
sys.path.insert(0, str(PRIOR_DIRECTORY))
import subsystem_registry as consolidation
from capability_registry import require, shape, bounded_text, identifier, load, posture

GENESIS = 'SENTINEL_GENESIS'
UNBOUND = 'SENTINEL_NO_REFERENCE'
POSTURE = dict(authority='NONE_CONFERRED', production_clearance=False)


def canonical(value):
    return consolidation.canonical(value).encode('ascii')


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def exact_digest(value):
    require(type(value) is str and re.fullmatch('[0-9a-f]{64}', value) is not None, 'digest shape')


def baseline_context():
    manifest = load(BASE_DIRECTORY / 'BASELINE.json')
    actual = {str(member.relative_to(PRIOR_DIRECTORY)) for member in PRIOR_DIRECTORY.rglob('*') if member.is_file() and '__pycache__' not in member.parts}
    require(type(manifest) is dict and len(manifest) == 24 and actual == set(manifest), 'baseline inventory')
    for name in sorted(actual):
        member = PRIOR_DIRECTORY / name
        require(not member.is_symlink() and member.stat().st_size <= 2097152, 'baseline member')
        require(hashlib.sha256(member.read_bytes()).hexdigest() == manifest[name], 'baseline digest')
    source = consolidation.source_records()
    projection = consolidation.validate_projection(load(PRIOR_DIRECTORY / 'SUBSYSTEM_REPORT.json'), source)
    return projection, source[3]


def subject_index(context):
    projection, inventory = context
    demands = {record['identity']: record for record in projection['demands']}
    candidates = {record['candidate_id']: record for record in inventory['candidates']}
    permitted = {}
    for contract in projection['contracts']:
        if contract['subsystem_id'] == 'HWS-C004':
            continue
        for link in contract['direct_candidate_links']:
            for candidate_id in link['candidates']:
                candidate = candidates[candidate_id]
                if re.fullmatch('[0-9a-f]{40}', candidate['implementation_blob']):
                    key = (link['requirement'], candidate_id, contract['subsystem_id'])
                    permitted[key] = (candidate['implementation_blob'], digest(demands[link['requirement']]), digest(candidate))
    return permitted


def empty_ledger(context):
    return dict(schema_version='0.6.0', posture='accounting_only', snapshot_sha256=digest(list(context)), records=[], **POSTURE)


def validate(ledger, context, expected_head=UNBOUND):
    shape(ledger, 'schema_version posture snapshot_sha256 records authority production_clearance')
    posture(ledger)
    require(ledger['schema_version']=='0.6.0' and ledger['posture']=='accounting_only', 'ledger contract')
    require(ledger['snapshot_sha256']==digest(list(context)), 'snapshot mismatch')
    records=ledger['records']
    require(type(records) is list and len(records)<=128, 'record ceiling')
    permitted=subject_index(context)
    previous=GENESIS
    indexed={}
    latest={}
    decision_used=set()
    withdrawn=set()
    for sequence, record in enumerate(records,1):
        shape(record,'record_id sequence previous_sha256 subject issuer record_kind disposition evidence related_record record_sha256 authority production_clearance')
        posture(record); identifier(record['record_id']); identifier(record['issuer'])
        require(type(record['sequence']) is int and record['sequence']==sequence and record['previous_sha256']==previous,'chain sequence')
        require(record['record_id'] not in indexed,'duplicate record identity')
        subject=record['subject']
        shape(subject,'requirement candidate subsystem implementation_blob requirement_sha256 candidate_sha256 environment scope')
        for field in ('requirement','candidate','subsystem','environment','scope'):
            bounded_text(subject[field])
        key=(subject['requirement'],subject['candidate'],subject['subsystem'])
        require(key in permitted,'no explicit eligible candidate link')
        require((subject['implementation_blob'],subject['requirement_sha256'],subject['candidate_sha256'])==permitted[key],'subject pin mismatch')
        evidence=record['evidence']; shape(evidence,'source_kind bytes_base64 sha256')
        require(evidence['source_kind'] in ('SYNTHETIC_FIXTURE','SUPPLIED_UNAUTHENTICATED_CLAIM'),'evidence kind')
        encoded=evidence['bytes_base64']; require(type(encoded) is str and 4<=len(encoded)<=10924,'evidence size')
        try:
            raw=base64.b64decode(encoded,validate=True)
        except (ValueError,binascii.Error) as error:
            raise ValueError('evidence encoding') from error
        require(0<len(raw)<=8192 and base64.b64encode(raw).decode('ascii')==encoded,'evidence canonical encoding')
        exact_digest(evidence['sha256']); require(hashlib.sha256(raw).hexdigest()==evidence['sha256'],'evidence digest')
        kind=record['record_kind']; disposition=record['disposition']; related=record['related_record']
        require(type(kind) is str and type(disposition) is str and type(related) is str,'claim types')
        subject_digest=digest(subject)
        claim_key=(subject_digest,record['issuer'],evidence['source_kind'])
        if kind=='QUALIFICATION_CLAIM':
            require(disposition in ('PASS_REPORTED','FAIL_REPORTED','UNRESOLVED_REPORTED') and related==UNBOUND,'qualification claim')
        elif kind=='DECISION_CLAIM':
            require(disposition in ('ACCEPTANCE_REPORTED','REFUSAL_REPORTED','HOLD_REPORTED') and related in indexed,'decision claim')
            prior=indexed[related]
            require(related not in withdrawn,'withdrawn qualification')
            require(prior['record_kind']=='QUALIFICATION_CLAIM' and prior['subject']==subject and prior['evidence']['source_kind']==evidence['source_kind'],'decision qualification binding')
            require(disposition!='ACCEPTANCE_REPORTED' or prior['disposition']=='PASS_REPORTED','acceptance requires reported pass')
            decision_key=(related,record['issuer'])
            require(decision_key not in decision_used,'duplicate decision claim'); decision_used.add(decision_key)
        elif kind=='WITHDRAWAL_CLAIM':
            require(disposition=='WITHDRAWAL_REPORTED' and related in indexed and latest.get(claim_key)==related,'withdrawal target')
            require(indexed[related]['record_kind']!='WITHDRAWAL_CLAIM','withdrawal of withdrawal')
            withdrawn.add(related)
        else:
            require(False,'unknown record kind')
        exact_digest(record['record_sha256'])
        require(digest({field:value for field,value in record.items() if field!='record_sha256'})==record['record_sha256'],'record digest')
        previous=record['record_sha256']; indexed[record['record_id']]=record; latest[claim_key]=record['record_id']
    if expected_head!=UNBOUND:
        require(expected_head==previous,'expected head mismatch')
    return dict(schema_version='0.6.0', posture='accounting_only', record_count=len(records), head_sha256=previous,
        external_head_authenticated=False, qualified_provider_count=0, cleared_hardwalls=0,
        external_trust_status='EXTERNAL_INTERFACE_UNAVAILABLE', **POSTURE)


if __name__=='__main__':
    try:
        print(json.dumps(validate(load(BASE_DIRECTORY/'DECISION_LEDGER.json'),baseline_context()),indent=2,sort_keys=True))
    except (ValueError,OSError) as error:
        print('REFUSED: '+str(error),file=sys.stderr)
        raise SystemExit(2)
