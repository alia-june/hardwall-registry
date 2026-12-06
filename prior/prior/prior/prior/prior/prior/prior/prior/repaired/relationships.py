"""Candidate relationship accounting; no inferred equivalence or admission."""
import hashlib
import json
import re
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'r02'))
from historical import baseline, validate as historical_validate, load, require

FILES = frozenset('baseline/EXAMPLE_SOURCE.txt baseline/registry.json baseline/registry.py baseline/test_registry.py baseline_manifest.json historical.py historical_registry.json test_historical.py'.split())
SYMMETRIC = frozenset({'EQUIVALENT','OVERLAPS','DISPARATE','CONTRADICTS','UNRESOLVED'})
DIRECTED = frozenset({'DEPENDS_ON','CONTAINS'})
KINDS = SYMMETRIC | DIRECTED
NO_AUTH = {'authority':'NONE_CONFERRED','production_clearance':False}

def inputs():
    pins = load(ROOT/'r02_manifest.json')
    require(type(pins) is dict and set(pins)==FILES, 'baseline manifest shape')
    for name in sorted(FILES):
        require(hashlib.sha256((ROOT/'r02'/name).read_bytes()).hexdigest()==pins[name], 'baseline mismatch: '+name)
    b=baseline(); h=load(ROOT/'r02'/'historical_registry.json'); historical_validate(h,b)
    return b,h

def nodes(b,h):
    result={x['key']: {'namespace':x['namespace'],'kind':'historical','scope':x['scope'], 'sources':{e['source_id'] for e in x['history']}} for x in h['hardwalls']}
    for x in b['requirements']:
        key='discovery-validator/'+x['id']
        require(key not in result,'node collision')
        result[key]={'namespace':'discovery-validator','kind':'candidate','scope':x['required_capability'],'sources':{o['source_id'] for o in b['occurrences'] if o['requirement_id']==x['id']}}
    return result

def exact(obj, keys, msg):
    require(type(obj) is dict and set(obj)==set(keys),msg)

def string(s):
    return type(s) is str and bool(s.strip()) and s==s.strip()

def validate(r,b,h):
    historical_validate(h,b)
    exact(r, ('schema_version','posture','authority','production_clearance','relationships'), 'root shape')
    require(r['schema_version']=='0.3.0' and r['posture']=='accounting_only','version/posture')
    require(r['authority']=='NONE_CONFERRED' and r['production_clearance'] is False,'authority forbidden')
    require(type(r['relationships']) is list,'relationship list required')
    index=nodes(b,h); ids=set(); signatures=set()
    for e in r['relationships']:
        exact(e, ('id','left','right','kind','state','basis','shared_scope','left_exclusions','right_exclusions','missing_evidence','evidence','authority','production_clearance'),'relationship shape')
        require(string(e['id']) and re.fullmatch(r'HWL-C[0-9]{3,}', e['id']) is not None,'relationship ID')
        require(e['id'] not in ids,'duplicate ID'); ids.add(e['id'])
        require(string(e['left']) and string(e['right']) and e['left'] in index and e['right'] in index,'unknown endpoint')
        require(e['left']!=e['right'],'self relationship')
        require(string(e['kind']) and e['kind'] in KINDS,'unknown kind')
        require(e['kind'] not in SYMMETRIC or e['left']<e['right'],'noncanonical symmetric order')
        signature=(e['kind'],e['left'],e['right']); require(signature not in signatures,'duplicate relationship'); signatures.add(signature)
        require(e['state']=='candidate_not_established','confirmation unsupported')
        require(e['authority']=='NONE_CONFERRED' and e['production_clearance'] is False,'authority forbidden')
        for key in ('basis','shared_scope','left_exclusions','right_exclusions','missing_evidence'):
            require(string(e[key]),'missing '+key)
        require(type(e['evidence']) is list,'evidence list required')
        covered=set(); seen=set()
        for ref in e['evidence']:
            exact(ref, ('endpoint','source_id','locator'),'evidence shape')
            require(string(ref['endpoint']) and ref['endpoint'] in (e['left'],e['right']),'evidence endpoint mismatch')
            require(string(ref['source_id']) and ref['source_id'] in index[ref['endpoint']]['sources'],'unbound source')
            require(string(ref['locator']),'missing locator')
            sig=(ref['endpoint'],ref['source_id'],ref['locator']); require(sig not in seen,'duplicate evidence'); seen.add(sig); covered.add(ref['endpoint'])
        require(covered=={e['left'],e['right']},'both endpoints require evidence')
    return True

def cycles(edges):
    # Iterative reachability: report vertices participating in directed cycles.
    graph={}
    for a,b in edges: graph.setdefault(a,set()).add(b)
    out=[]
    for start in sorted(graph):
        seen=set(); todo=list(graph[start])
        while todo:
            x=todo.pop()
            if x==start: out.append(start); break
            if x not in seen: seen.add(x); todo.extend(graph.get(x,()))
    return out

def report(r,b,h):
    validate(r,b,h); index=nodes(b,h); pairs={}; counts={k:0 for k in sorted(KINDS)}
    for e in r['relationships']:
        counts[e['kind']]+=1
        pairs.setdefault(tuple(sorted((e['left'],e['right']))),[]).append(e)
    review=[]
    for (a,z),es in sorted(pairs.items()):
        kinds={e['kind'] for e in es}; flags=[]
        if 'CONTRADICTS' in kinds: flags.append('CONTRADICTION_REVIEW')
        if 'EQUIVALENT' in kinds and kinds & {'DISPARATE','CONTRADICTS','UNRESOLVED'}: flags.append('EQUIVALENCE_TENSION_REVIEW')
        if len([e for e in es if e['kind']=='CONTAINS'])>1: flags.append('MUTUAL_CONTAINMENT_REVIEW')
        if flags: review.append({'endpoints':[a,z],'relationships':sorted(e['id'] for e in es),'flags':flags})
    return {'node_count':len(index),'relationship_count':len(r['relationships']),'counts':counts,
        'cross_namespace_candidates':sum(index[e['left']]['namespace']!=index[e['right']]['namespace'] for e in r['relationships']),
        'pair_review':review,'dependency_cycle_nodes':cycles([(e['left'],e['right']) for e in r['relationships'] if e['kind']=='DEPENDS_ON']),
        'containment_cycle_nodes':cycles([(e['left'],e['right']) for e in r['relationships'] if e['kind']=='CONTAINS']),
        'confirmed_equivalence_count':0,'merged_nodes':0,'qualified_providers':0,**NO_AUTH}

if __name__=='__main__':
    try:
        b,h=inputs(); print(json.dumps(report(load(ROOT/'relationships.json'),b,h),indent=2,sort_keys=True))
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as exc:
        sys.exit('REJECTED: '+str(exc))
