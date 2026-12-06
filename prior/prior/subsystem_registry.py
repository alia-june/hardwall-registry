"""Read-only consolidation of the pinned R04 accounting snapshot."""
import hashlib
import json
import pathlib
import sys

BASE_DIRECTORY = pathlib.Path(__file__).resolve().parent
PRIOR_DIRECTORY = BASE_DIRECTORY / 'prior'
RELATIONSHIP_DIRECTORY = PRIOR_DIRECTORY / 'prior/prior/prior/prior/prior/repaired'
sys.path.insert(0, str(PRIOR_DIRECTORY))
import capability_registry as inventory_engine
sys.path.insert(0, str(RELATIONSHIP_DIRECTORY))
import relationships as relationship_engine

# Generated draft contract scopes, not approved subsystem specifications.
CONTRACT_SCOPES = {
    'HWS-C001': 'Acquire authorized evidence with explicit source and coverage accounting.',
    'HWS-C002': 'Preserve provenance, chronology and continuity claims with explicit evidence ceilings.',
    'HWS-C003': 'Account for externally established authority and scope without granting either.',
    'HWS-C004': 'Record dependency on External Trust; implementation and qualification are outside registry scope.',
    'HWS-C005': 'Retain obligations and reconcile interruption and recovery evidence without reinstatement.',
    'HWS-C006': 'Examine artifact structure, integrity and stated commitments without authenticating origin.',
    'HWS-C007': 'Qualify bounded media access and storage behavior without assuming physical enforcement.',
    'HWS-C008': 'Compare interface contracts and interlock compatible instruments without implicit dispatch.',
    'HWS-C009': 'Qualify resource limits, platform behavior and failure-domain constraints in stated environments.',
    'HWS-C010': 'Evaluate declared predicates and test evidence with explicit coverage and proof ceilings.',
    'HWS-C011': 'Account for authorized transport requirements; no transport provider is admitted.',
    'HWS-C012': 'Record production admission prerequisites without issuing admission.',
}
POSTURE = dict(authority='NONE_CONFERRED', production_clearance=False)


def verify_baseline():
    manifest = inventory_engine.load(BASE_DIRECTORY / 'BASELINE.json')
    inventory_engine.require(type(manifest) is dict and len(manifest) == 20, 'baseline inventory')
    actual = {str(member.relative_to(PRIOR_DIRECTORY)) for member in PRIOR_DIRECTORY.rglob('*') if member.is_file() and '__pycache__' not in member.parts}
    inventory_engine.require(actual == set(manifest), 'baseline membership')
    for member in sorted(actual):
        member_path = PRIOR_DIRECTORY / member
        inventory_engine.require(not member_path.is_symlink() and member_path.stat().st_size <= 2097152, 'baseline member')
        inventory_engine.require(hashlib.sha256(member_path.read_bytes()).hexdigest() == manifest[member], 'baseline digest mismatch')


def source_records():
    verify_baseline()
    candidate_records, historical_records = relationship_engine.inputs()
    relationship_records = inventory_engine.load(RELATIONSHIP_DIRECTORY / 'relationships.json')
    capability_records = inventory_engine.load(PRIOR_DIRECTORY / 'capability_inventory.json')
    return candidate_records, historical_records, relationship_records, capability_records


def consolidate(candidate_records, historical_records, relationship_records, capability_records):
    relationship_engine.validate(relationship_records, candidate_records, historical_records)
    inventory_engine.validate(capability_records)
    demands = {}
    for record in candidate_records['requirements']:
        identity = 'discovery-validator/' + record['id']
        demands[identity] = dict(identity=identity, namespace='discovery-validator', kind='candidate_requirement',
            original_scope=record['required_capability'], conditions=record['unresolved_conditions'],
            source_references=sorted({occurrence['source_id'] for occurrence in candidate_records['occurrences'] if occurrence['requirement_id']==record['id']}),
            subsystem_references=[record['candidate_subsystem']], disposition='RETAINED_UNQUALIFIED')
    for record in historical_records['hardwalls']:
        identity = record['key']
        inventory_engine.require(identity not in demands, 'identity collision')
        demands[identity] = dict(identity=identity, namespace=record['namespace'], kind='historical_hardwall',
            original_scope=record['scope'], conditions=record['reported_conditions'],
            source_references=sorted({event['source_id'] for event in record['history']}),
            subsystem_references=sorted(record['subsystem_links']), disposition=record['operational_status'])
    contracts = []
    for subsystem in sorted(candidate_records['subsystems'], key=lambda record: record['id']):
        identity = subsystem['id']
        members = sorted(key for key, demand in demands.items() if identity in demand['subsystem_references'])
        namespaces = sorted({demands[key]['namespace'] for key in members})
        external = identity == 'HWS-C004'
        candidates = sorted(record['candidate_id'] for record in capability_records['candidates'] if identity in record['subsystem_candidates'] and not external)
        direct = []
        for key in members:
            if demands[key]['kind'] == 'candidate_requirement' and not external:
                short_identity = key.split('/')[1]
                linked = sorted(record['candidate_id'] for record in capability_records['candidates'] if short_identity in record['requirement_links'] and record['candidate_id'] in candidates)
                if linked:
                    direct.append(dict(requirement=key, candidates=linked, status='CANDIDATE_MATCH_NOT_QUALIFIED'))
        direct_ids = {provider for link in direct for provider in link['candidates']}
        relations = sorted(record['id'] for record in relationship_records['relationships'] if record['left'] in members and record['right'] in members)
        contracts.append(dict(subsystem_id=identity, historical_name=subsystem['name'], designation='external-trust' if external else subsystem['name'],
            draft_scope=CONTRACT_SCOPES[identity], contract_status='EXTERNAL_DEPENDENCY_ONLY' if external else 'DRAFT_NOT_ADOPTED',
            demand_references=members, namespaces=namespaces, cross_project_review=len(namespaces)>=2,
            direct_candidate_links=direct, category_only_candidates=sorted(set(candidates)-direct_ids),
            internal_relationship_references=relations, qualified_providers=[], implementation_admitted=False, **POSTURE))
    return dict(schema_version='0.5.0', posture='accounting_only', **POSTURE,
        demands=[demands[key] for key in sorted(demands)], contracts=contracts,
        relationships=sorted(relationship_records['relationships'],key=lambda record: record['id']),
        external_dependencies=capability_records['external_dependencies'],
        summary=dict(demand_count=len(demands), historical_count=sum(record['kind']=='historical_hardwall' for record in demands.values()),
            candidate_requirement_count=sum(record['kind']=='candidate_requirement' for record in demands.values()),
            subsystem_count=len(contracts), cross_project_review_count=sum(record['cross_project_review'] for record in contracts),
            direct_requirement_link_count=sum(len(record['direct_candidate_links']) for record in contracts),
            confirmed_equivalence_count=0, merged_nodes=0, qualified_provider_count=0, cleared_hardwalls=0))


def canonical(record):
    return json.dumps(record,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':'))


def validate_projection(projection, source):
    expected = consolidate(*source)
    # Exact type-sensitive comparison avoids Python True == 1.
    inventory_engine.require(canonical(projection) == canonical(expected), 'projection differs from derived accounting')
    return expected


if __name__ == '__main__':
    print(json.dumps(consolidate(*source_records()),sort_keys=True,indent=2))
