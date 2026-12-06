# Hardwall Registry

**v0.8.0 public-preview candidate — research prototype; publication pending owner approval.**

A read-only accounting instrument for architectural obstructions, recurring subsystem requirements, reusable capabilities, and evidence-bound qualification claims. It neither executes providers nor makes authorization decisions.

## Why this exists

When multiple instruments encounter a similar obstruction, record the shared requirement instead of repeatedly building isolated workarounds. A common subsystem category is not proof of a common cause, a common implementation, independent providers, or permission to proceed.

## Try the example

Use a trusted Linux environment with Python 3.13.5, a stable filesystem and reviewed source. No external Python packages or network access are required. Extract into a dedicated directory, then run:

```sh
python -B registry_cli.py
python -B registry_cli.py --ledger example-ledger.json
```

The second command requires a separately supplied ledger file, compatible with the exact example snapshot. The default empty ledger is bundled under `prior/DECISION_LEDGER.json`. Optionally use `--expected-head` with an independently retained expected digest; comparison alone does not authenticate the head.

The bundled requirement and historical records are **synthetic illustrations adapted from earlier research**; their identifiers are illustrative and are not live project decisions. The capability inventory references a real public source catalog. Its implementation pins and candidate links do not constitute provider admission. The original project names retained in certain identifiers are compatibility labels, not evidence of operational status.

Expected example counts: 18 requirements (including 11 illustrative historical hardwalls), 12 subsystem drafts, 26 capability candidates, five recorded implementation pins, zero decision records, zero qualified providers and zero cleared hardwalls.

## Architecture

```text
requirements + occurrence accounting
    |
historical records -> relationship review
    |
capability inventory -> subsystem consolidation
    |
qualification and decision claims
    |
read-only composition and reporting

External Trust: separate dependency, not implemented here.
```

All levels preserve the non-authorizing posture. A decision record is an unauthenticated claim; even a reported acceptance cannot clear a hardwall. A shared capability does not establish independence.

## Reproduce the core tests

```sh
python -B run_core_regression.py
python -B test_composition_registry.py
python -OB test_composition_registry.py
python -B meta_composition.py
```

The mutation harness writes disposable copies and runs reviewed test code. Do not run it in an operational environment or treat it as an untrusted-code sandbox. The nested directory structure is retained for compatibility with the original core imports. Do not move or edit pinned members independently. `-B` prevents creation of bytecode cache files inside the pinned tree.

Fresh local qualification: 129 core methods and 17 composition methods passed per Python mode (292 executions), eight deliberate composition mutants detected. See `PUBLIC_QUALIFICATION.json`. The larger historical resource, containment, cleanup, evidence-binding and full hammer suites are not included in this reduced distribution and were not rerun.

See `NOTICE.md`, `LIMITATIONS.md` and `SECURITY.md`. The newly authored registry code is licensed under MIT (see `LICENSE`); the upstream MIT notice and attribution are preserved for the identified upstream components. No production use or publication clearance is implied.
