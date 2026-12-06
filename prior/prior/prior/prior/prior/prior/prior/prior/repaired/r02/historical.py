"""Historical hardwall accounting only. No merges, clearance or provider admission."""
import hashlib
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'baseline'))
from registry import load, require, unique, no_none, validate as validate_baseline, exact, text_fields, list_fields, texts

def baseline():
    manifest = load(ROOT/'baseline_manifest.json')
    require(set(manifest)=={'EXAMPLE_SOURCE.txt','registry.json','registry.py','test_registry.py'}, 'unexpected baseline manifest')
    for name,digest in manifest.items():
        require(hashlib.sha256((ROOT/'baseline'/name).read_bytes()).hexdigest()==digest,'baseline mismatch: '+name)
    r=load(ROOT/'baseline'/'registry.json')
    validate_baseline(r)
    return r

def validate(r,b):
    validate_baseline(b)
    exact(r, "schema_version posture authority production_clearance sources hardwalls followup_leads merge_decisions qualified_providers")
    text_fields(r, "schema_version posture authority")
    list_fields(r, "sources hardwalls followup_leads merge_decisions qualified_providers")
    for s in r['sources']:
        exact(s, "id kind locator ceiling"); text_fields(s, "id kind locator ceiling")
        require(s['kind'] in {'retrieved_user_constraint','retrieved_conversation_summary','indexed_document_excerpt','synthetic_fixture'}, 'unknown source kind')
    for h in r['hardwalls']:
        exact(h, "key namespace original_id title scope reported_conditions history subsystem_links operational_status authority production_clearance")
        text_fields(h, "key namespace original_id title scope operational_status authority")
        texts(h['reported_conditions'], True); texts(h['subsystem_links']); list_fields(h, "history")
        for e in h['history']:
            exact(e, "source_id reported_state detail"); text_fields(e, "source_id reported_state detail")
    for lead in r['followup_leads']:
        exact(lead, "source_id requirement_id detail"); text_fields(lead, "source_id requirement_id detail")
    require(set(r)=={'schema_version','posture','authority','production_clearance','sources','hardwalls','followup_leads','merge_decisions','qualified_providers'},'unexpected root fields')
    require(r['schema_version']=='0.2.0' and r['posture']=='accounting_only','invalid version or posture')
    require(r['authority']=='NONE_CONFERRED' and r['production_clearance'] is False,'authority prohibited')
    require(r['merge_decisions']==[] and r['qualified_providers']==[],'admission unsupported')
    sources=unique(r['sources'],'id'); keys=unique(r['hardwalls'],'key')
    subs={s['id'] for s in b['subsystems']}; reqs={x['id'] for x in b['requirements']}
    for s in r['sources']:
        require(set(s)=={'id','kind','locator','ceiling'},'source shape')
        require(s['ceiling'] in {'secondary_report','documented_claim'} and bool(s['locator'].strip()),'source ceiling')
    for h in r['hardwalls']:
        require(set(h)=={'key','namespace','original_id','title','scope','reported_conditions','history','subsystem_links','operational_status','authority','production_clearance'},'hardwall shape')
        require(all(isinstance(h[k],str) and h[k].strip() for k in ('namespace','original_id','title','scope')),'missing identity or scope')
        require('/' not in h['namespace'] and '/' not in h['original_id'] and h['key']==h['namespace']+'/'+h['original_id'],'invalid namespaced key')
        require(h['operational_status']=='SENTINEL_UNVERIFIED' and h['authority']=='NONE_CONFERRED' and h['production_clearance'] is False,'operational admission prohibited')
        require(bool(h['reported_conditions']) and bool(h['history']),'missing history or conditions')
        require(len(set(h['subsystem_links']))==len(h['subsystem_links']) and set(h['subsystem_links'])<=subs,'invalid provisional subsystem links')
        for e in h['history']:
            require(set(e)=={'source_id','reported_state','detail'} and e['source_id'] in sources and bool(e['detail'].strip()),'invalid historical event')
            require(e['reported_state'] in {'HALTED_AT_CONTRACT_BOUNDARY','HALTED_AT_RELEASE_BOUNDARY','retained','reported_scoped_relaxation','active','outstanding_requirement'},'unsupported reported state')
    require({'recovery-framework/'+x['id'] for x in b['reserved_identifiers']}<=keys,'reserved historical identity missing')
    for lead in r['followup_leads']:
        require(set(lead)=={'source_id','requirement_id','detail'} and lead['source_id'] in sources and lead['requirement_id'] in reqs and bool(lead['detail'].strip()),'bad followup reference')
    return True

def report(r,b):
    validate(r,b)
    out=[]
    for s in b['subsystems']:
        hs=sorted(h['key'] for h in r['hardwalls'] if s['id'] in h['subsystem_links'])
        rs=sorted(x['id'] for x in b['requirements'] if x['candidate_subsystem']==s['id'])
        projects=sorted({h.split('/')[0] for h in hs}|({'discovery-validator'} if rs else set()))
        out.append(dict(subsystem_id=s['id'],historical_records=hs,baseline_candidate_requirements=rs,project_labels=projects,review_candidate=len(projects)>=2,confirmed_equivalence_count=0,authority='NONE_CONFERRED',production_clearance=False))
    return out
if __name__=='__main__':
    try:
        print(json.dumps(report(load(ROOT/'historical_registry.json'),baseline()),indent=2))
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:
        sys.exit('REJECTED: '+str(e))
