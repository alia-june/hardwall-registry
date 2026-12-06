"""Read-only inventory accounting. Never imports or invokes a provider."""
import pathlib
import sys
import re
import json
import hashlib
from collections import Counter
BASE_DIRECTORY = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIRECTORY / 'prior/prior/prior/prior'))
from resource_guard import load, decode, Rejected

SUBSYSTEMS = frozenset(f'HWS-C{number:03}' for number in range(1,13))
REQUIREMENTS = frozenset(f'HWR-C{number:03}' for number in range(1,8))
SOURCE_SENTINEL = 'SENTINEL_SOURCE_NOT_PINNED'
MEMBER_SENTINEL = 'SENTINEL_NOT_COMPARED'
COMMIT = '1b8bee004216936fcadf46d73245b34ca99fad1e'
ROOT_URL = 'https://github.com/alia-june/ready-made-tools/blob/' + COMMIT + '/'

class Refused(ValueError):
    pass

def require(condition, message):
    if not condition:
        raise Refused(message)

def shape(record, fields):
    require(type(record) is dict and set(record) == set(fields.split()), 'record shape')

def bounded_text(value):
    require(type(value) is str and 5 <= len(value) <= 512 and value.strip() == value and all(ord(character) >= 32 and ord(character) != 127 for character in value), 'bounded text')

def identifier(value):
    bounded_text(value)
    require(re.fullmatch('[a-z][a-z0-9-]{4,79}', value) is not None, 'identifier')

def blob_digest(value):
    require(type(value) is str and re.fullmatch('[0-9a-f]{40}',value) is not None,'blob digest')

def sequence(value, maximum):
    require(type(value) is list and len(value) <= maximum, 'list shape or ceiling')

def references(value, permitted):
    sequence(value, 12)
    require(all(type(reference) is str and reference in permitted for reference in value), 'reference')
    require(len(set(value)) == len(value), 'duplicate reference')

def posture(record):
    require(record['authority'] == 'NONE_CONFERRED' and record['production_clearance'] is False,'authority escalation')

def validate(inventory):
    shape(inventory, 'schema_version posture authority production_clearance sources candidates external_dependencies')
    require(inventory['schema_version']=='0.4.0' and inventory['posture']=='accounting_only','inventory contract')
    posture(inventory)
    sequence(inventory['sources'], 64)
    sources = set()
    for source in inventory['sources']:
        shape(source,'source_id locator digest_kind digest')
        identifier(source['source_id']); bounded_text(source['locator']); blob_digest(source['digest'])
        require(source['digest_kind']=='git_blob_sha1' and source['locator'].startswith(ROOT_URL), 'source scope')
        relative = source['locator'][len(ROOT_URL):]
        require(re.fullmatch('[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*',relative) is not None and all(part not in ('.','..') for part in relative.split('/')),'source path')
        require(source['source_id'] not in sources,'duplicate source'); sources.add(source['source_id'])
    sequence(inventory['candidates'], 256)
    candidates=set()
    compared_members=set()
    for candidate in inventory['candidates']:
        shape(candidate,'candidate_id source_id interface capability proof_ceiling subsystem_candidates implementation_blob local_member requirement_links status authority production_clearance')
        identifier(candidate['candidate_id']); identifier(candidate['source_id'])
        require(candidate['candidate_id'] not in candidates, 'duplicate candidate'); candidates.add(candidate['candidate_id'])
        require(candidate['source_id'] in sources,'unknown source')
        for field in ('interface','capability','proof_ceiling'):
            # A documented interface can be a short symbol (e.g. verify).
            bounded_text(candidate[field])
        posture(candidate); require(candidate['status']=='CANDIDATE_NOT_ADMITTED','provider admission')
        references(candidate['subsystem_candidates'],SUBSYSTEMS-{'HWS-C004'})
        references(candidate['requirement_links'],REQUIREMENTS-{'HWR-C002'})
        require(bool(candidate['subsystem_candidates']),'missing subsystem mapping')
        if candidate['implementation_blob'] != SOURCE_SENTINEL:
            blob_digest(candidate['implementation_blob'])
        member=candidate['local_member']
        if member != MEMBER_SENTINEL:
            require(type(member) is str and member in ('prior/upstream/obligations.py','prior/upstream/ledger_glue.py'),'unreviewed local member')
            require({'persistent-obligation-ledger':'prior/upstream/obligations.py','ledger-transaction-glue':'prior/upstream/ledger_glue.py'}.get(candidate['candidate_id'],'SENTINEL_UNMAPPED') == member,'member identity mismatch')
            require(member not in compared_members,'duplicate local member'); compared_members.add(member)
            blob_digest(candidate['implementation_blob'])
            raw = (BASE_DIRECTORY / 'prior' / member).read_bytes()
            require(hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest() == candidate['implementation_blob'],'local blob mismatch')
    require(inventory['external_dependencies'] == [{'dependency_id':'external-trust','subsystem_reference':'HWS-C004','status':'EXTERNAL_INTERFACE_UNAVAILABLE','implementation_scope':'OUTSIDE_REGISTRY','provider':'SENTINEL_NOT_ADMITTED'}], 'external trust boundary')
    return inventory

def report(inventory):
    validate(inventory)
    candidates=inventory['candidates']
    counts=Counter(reference for candidate in candidates for reference in candidate['subsystem_candidates'])
    links={reference:sorted(candidate['candidate_id'] for candidate in candidates if reference in candidate['requirement_links']) for reference in sorted(REQUIREMENTS)}
    # Identical implementation pins are counted once; unknown pins are never assumed distinct.
    return dict(posture='accounting_only',authority='NONE_CONFERRED',production_clearance=False,candidate_count=len(candidates),qualified_provider_count=0,recorded_implementation_blob_count=len({candidate['implementation_blob'] for candidate in candidates if candidate['implementation_blob']!=SOURCE_SENTINEL}),local_blob_matches=sum(candidate['local_member']!=MEMBER_SENTINEL for candidate in candidates),subsystem_candidate_counts={subsystem:counts[subsystem] for subsystem in sorted(SUBSYSTEMS)},requirement_candidate_links=links,external_dependencies=inventory['external_dependencies'])

if __name__=='__main__':
    try:
        print(json.dumps(report(load(BASE_DIRECTORY/'capability_inventory.json')),sort_keys=True,indent=2))
    except (Refused, Rejected, OSError) as error:
        print('REFUSED: '+str(error),file=sys.stderr)
        raise SystemExit(2)
