"""Rerun the active core registry suites in separate processes/import namespaces."""
import pathlib, subprocess, sys, re, json
ROOT_DIRECTORY=pathlib.Path(__file__).resolve().parent
SUITES=[('R01','prior/prior/prior/prior/prior/prior/prior/prior/repaired/r02/baseline/test_registry.py'),('R02','prior/prior/prior/prior/prior/prior/prior/prior/repaired/r02/test_historical.py'),('R03','prior/prior/prior/prior/prior/prior/prior/prior/repaired/test_relationships.py'),('R03-repair','prior/prior/prior/prior/prior/prior/prior/prior/test_repair.py'),('R04','prior/prior/prior/test_capability_registry.py'),('R05','prior/prior/test_subsystem_registry.py'),('R06','prior/test_decision_registry.py')]
# Exact active paths; no discovery of historical duplicates.
results=[]
for mode in ('-B','-OB'):
    for label,relative in SUITES:
        source=ROOT_DIRECTORY/relative
        run=subprocess.run([sys.executable,mode,source.name],cwd=source.parent,capture_output=True,timeout=30)
        stderr=run.stderr.decode('utf8','replace'); stdout=run.stdout.decode('utf8','replace'); found=re.search(r'Ran (\d+) tests?',stderr+'\n'+stdout)
        results.append(dict(mode=mode,suite=label,exit_code=run.returncode,test_methods=int(found.group(1)) if found else 0,stdout=stdout,stderr=stderr,passed=run.returncode==0 and bool(found)))
print(json.dumps(results,indent=2,sort_keys=True)); raise SystemExit(0 if all(record['passed'] for record in results) else 1)
