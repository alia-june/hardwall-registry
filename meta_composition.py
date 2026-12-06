"""Disposable source mutations; detect assertion failures, not arbitrary crashes."""
import json, pathlib, shutil, subprocess, sys, tempfile
ROOT_DIRECTORY=pathlib.Path(__file__).resolve().parent
MUTATIONS=[
 ('disable-manifest-pin','baseline_guard.py',"require(hashlib.sha256(raw).hexdigest() == MANIFEST_SHA256, 'manifest pin mismatch')","pass # mutation",'BoundaryTests.test_baseline_mutations'),
 ('disable-member-digest','baseline_guard.py',"require(hashlib.sha256(bounded_read(member, 2097152)).hexdigest() == manifest[relative], 'baseline member digest')","pass # mutation",'BoundaryTests.test_preimport_refusal'),
 ('ignore-conflict','composition_registry.py',"if len({record['disposition'] for record in active}) > 1:","if False:",'CompositionTests.test_contradictory_qualification'),
 ('ignore-stale-support','composition_registry.py',"if prior['record_id'] in withdrawn or latest_qualification[key] != prior['record_id']:","if False:",'CompositionTests.test_stale_support'),
 ('merge-evidence-classes','composition_registry.py',"subject_key = (engine.digest(record['subject']), record['evidence']['source_kind'])","subject_key = (engine.digest(record['subject']), 'MERGED')",'CompositionTests.test_separate_evidence_class'),
 ('inflate-independence','composition_registry.py',"independent_provider_count=0,","independent_provider_count=5,",'CompositionTests.test_acceptance_non_authorizing'),
 ('ignore-expected-head','composition_registry.py',"result = engine.validate(ledger, context, expected_head)","result = engine.validate(ledger, context)",'CompositionTests.test_pin_and_truncation'),
 ('false-clearance','composition_registry.py',"return dict(schema_version='0.8.0', posture='accounting_only', authority='NONE_CONFERRED', production_clearance=False,","return dict(schema_version='0.8.0', posture='accounting_only', authority='NONE_CONFERRED', production_clearance=True,",'CompositionTests.test_acceptance_non_authorizing'),
]
def run(directory, method):
    result=subprocess.run([sys.executable,'-B','test_composition_registry.py',method],cwd=directory,capture_output=True,timeout=20)
    return dict(exit_code=result.returncode,stdout=result.stdout.decode('utf8','replace'),stderr=result.stderr.decode('utf8','replace'))
def main():
    receipts=[]
    for name,filename,original,replacement,method in MUTATIONS:
        with tempfile.TemporaryDirectory() as temporary:
            directory=pathlib.Path(temporary); shutil.copytree(ROOT_DIRECTORY/'prior',directory/'prior')
            for member in ('BASELINE.json','baseline_guard.py','composition_registry.py','registry_cli.py','test_composition_registry.py'):
                shutil.copy2(ROOT_DIRECTORY/member,directory/member)
            control=run(directory,method); target=directory/filename; source=target.read_text()
            if source.count(original)!=1: raise RuntimeError('mutation locator not unique')
            target.write_text(source.replace(original,replacement,1)); mutant=run(directory,method)
            detected=control['exit_code']==0 and mutant['exit_code']==1 and 'AssertionError' in mutant['stderr'] and 'FAIL:' in mutant['stderr'] and 'ERROR:' not in mutant['stderr']
            receipts.append(dict(mutation=name,method=method,detected=detected,control=control,mutant=mutant))
    report=dict(scope='synthetic disposable mutations',detected=sum(record['detected'] for record in receipts),total=len(receipts),results=receipts,authority='NONE_CONFERRED',production_clearance=False)
    print(json.dumps(report,indent=2,sort_keys=True)); return 0 if report['detected']==report['total'] else 1
if __name__=='__main__': raise SystemExit(main())
