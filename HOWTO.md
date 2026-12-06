# HOWTO — Hardwall Registry

A practical walkthrough for the v0.8.0 public-preview baseline on `main`. This guide covers the existing read-only CLI and synthetic test fixtures, not a general registry-authoring or provider-dispatch interface.

## 1. Prepare a research environment

Use reviewed source, Python 3.13.5 (the tested version), Git, and a trusted, unprivileged Linux environment with a stable filesystem. No third-party Python packages are required. Native Windows and other platforms are not qualified; the guard requires OS features used by the Linux implementation. A Linux VM or WSL can provide a Linux environment, but has not separately been qualified by this project.

```sh
git clone https://github.com/alia-june/hardwall-registry.git
cd hardwall-registry
git rev-parse HEAD
python --version
python -B registry_cli.py --help
```

Record the checked-out commit and interpreter version with your results. Do not rename, flatten, or edit the nested `prior/` directories. Use `-B` on all Python invocations to avoid creating `__pycache__` entries in the pinned inventory. Do not run these experiments with credentials, operational data, or unreviewed source.

## 2. Check local baseline integrity

From the repository root:

```sh
python -B -c "import baseline_guard as g; print(g.verify_baseline())"
```

A successful call returns the guard's expected manifest digest. The guard checks the manifest bytes and the exact 28-member retained inventory. It rejects unexpected files, symlinks at checked boundaries, and mismatched member bytes.

This is a local byte-integrity check under a trusted guard and stable-directory assumption, not proof of independent authenticity. A coherently replaced guard and pins could defeat the expectation. See [LIMITATIONS.md](LIMITATIONS.md).

## 3. Produce and interpret the default report

```sh
python -B registry_cli.py
python -B registry_cli.py > /tmp/hwr-report.json
python -B -m json.tool /tmp/hwr-report.json
```

The redirection is performed by the shell, not by the registry. The CLI reads the bundled `prior/DECISION_LEDGER.json` by default and writes a report to standard output. A valid report is JSON; no provider is invoked.

| Field | Expected default value | Interpretation |
|---|---|---|
| schema_version | 0.8.0 | Composition report schema, not the input ledger schema |
| posture | accounting_only | Reports claims, not authority |
| authority | NONE_CONFERRED | No agency is granted |
| requirement_count | 18 | Synthetic example demands |
| subsystem_count | 12 | Draft groupings |
| capability_candidate_count | 26 | Catalog candidates |
| implementation_pin_count | 5 | Distinct recorded implementation blobs |
| record_count | 0 | Bundled decision ledger is empty |
| head_sha256 | SENTINEL_GENESIS | Empty-chain marker, not a SHA-256 digest |
| head_comparison | NOT_REQUESTED | No expected head supplied |
| external_head_authenticated | false | Head is not externally authenticated |
| external_trust_status | EXTERNAL_INTERFACE_UNAVAILABLE | Separate trust dependency unavailable |
| independent_provider_count | 0 | Independence not established |
| qualified_provider_count | 0 | No providers qualified |
| cleared_hardwalls | 0 | No hardwalls cleared |
| production_clearance | false | No production authorization |

Empty `contradictory_claim_groups`, `stale_support_decisions` and `withdrawn_records` mean there are no such recorded findings in the empty ledger, not that all possible claims are sound.

## 4. Supply a separate ledger and compare the head

An input ledger must conform to the retained decision schema (0.6.0), bind the exact snapshot and have the permitted subjects and evidence. The CLI is not a ledger editor.

```sh
python -B registry_cli.py --ledger prior/DECISION_LEDGER.json
python -B registry_cli.py --expected-head SENTINEL_GENESIS
```

The second command compares the bundled empty chain to its expected genesis marker. A successful comparison produces `MATCHED_SUPPLIED_PIN`, while `external_head_authenticated` remains false.

A nonempty ledger can be supplied with `--ledger /path/to/reviewed-ledger.json` and its independently retained expected head with `--expected-head`. Do not obtain the expected head solely from the ledger being checked and then treat it as independent evidence.

To demonstrate a harmless refusal on the empty example:

```sh
python -B registry_cli.py --expected-head "$(printf '%064d' 0)"
echo "$?"
```

Expected: exit 2, a JSON refusal on standard error, and no report on standard output. The CLI intentionally does not echo the supplied contents or local paths in its refusal receipt. The normal successful exit is 0; command-line argument errors also may exit 2.

## 5. Understand the claim model

A subject binds the requirement, candidate and subsystem to implementation, requirement and candidate pins, plus environment and scope. The snapshot digest binds the ledger to the retained context. A record has its sequence, previous digest, issuer label, evidence bytes and digest, related-record identity, disposition and its own digest.

| Record kind | Accepted dispositions in the retained schema |
|---|---|
| QUALIFICATION_CLAIM | PASS_REPORTED, FAIL_REPORTED, UNRESOLVED_REPORTED |
| DECISION_CLAIM | ACCEPTANCE_REPORTED, REFUSAL_REPORTED, HOLD_REPORTED |
| WITHDRAWAL_CLAIM | WITHDRAWAL_REPORTED |

Evidence classes are `SYNTHETIC_FIXTURE` and `SUPPLIED_UNAUTHENTICATED_CLAIM`. A decision must refer to an eligible qualification for the same subject and evidence class. Acceptance requires a reported pass. A withdrawal has issuer/subject/class and latest-record constraints. Evidence is nonempty canonical Base64 with its SHA-256 digest; decoded evidence is limited to 8192 bytes per record, the ledger to 128 records, and the CLI file read to 2097152 bytes. These are implementation limits, not system-wide resource guarantees.

None of these structural checks authenticates the issuer or establishes that a claimed pass is true.

## 6. Explore a synthetic claim sequence

This example adapts the repository's existing decision and composition tests. It uses their retained fixture helpers, not a supported production writing API. Run from the repository root; all changes are to Python objects in memory.

```python
import json
import composition_registry as composition

engine, context = composition.open_context()
import test_decision_registry as fixtures

ledger = engine.empty_ledger(context)
subject = fixtures.subject(context)
first = fixtures.append(ledger, subject)
decision = fixtures.append(
    ledger, subject,
    kind="DECISION_CLAIM",
    disposition="ACCEPTANCE_REPORTED",
    related=first["record_id"],
    issuer="fixture-reviewer",
)

def report():
    raw = json.dumps(ledger).encode("utf-8")
    result = composition.compose(raw)
    if (result["authority"] != "NONE_CONFERRED"
            or result["production_clearance"] is not False
            or result["cleared_hardwalls"] != 0
            or result["qualified_provider_count"] != 0):
        raise RuntimeError("unexpected authorization result")
    return result

initial = report()
print(initial["record_count"], initial["cleared_hardwalls"])

fixtures.append(ledger, subject, disposition="FAIL_REPORTED")
later = report()
print(later["stale_support_decisions"])
if later["stale_support_decisions"] != [decision["record_id"]]:
    raise RuntimeError("unexpected stale-support report")
```

For example, launch `python -B` from the root and paste the snippet into the interpreter. Expected values: first, `2 0`; then `['record-0002']`. A new qualification from the same fixture issuer supersedes the earlier qualification for the same subject and evidence class. The earlier decision is reported as stale, not silently deleted.

The example's candidate identity comes from the bundled test helper and is tied to the retained snapshot. Do not replace it with an arbitrary provider name. The registry does not authorize that provider or clear its associated obstruction.

To explore contradictory active qualifications from distinct issuers and withdrawal behavior without creating an external ledger file, run the existing focused tests:

```sh
python -B test_composition_registry.py CompositionTests.test_contradictory_qualification
python -B test_composition_registry.py CompositionTests.test_withdrawn_support
python -B test_composition_registry.py CompositionTests.test_separate_evidence_class
python -B test_composition_registry.py CompositionTests.test_pin_and_truncation
```

These demonstrate bounded accounting behaviors on synthetic evidence. They are not proof of real-world trust or permission.

## 7. Reproduce the retained qualification

```sh
python -B run_core_regression.py > /tmp/hwr-core.json
python -B test_composition_registry.py
python -OB test_composition_registry.py
python -B meta_composition.py > /tmp/hwr-mutations.json
```

Run each command in a disposable reviewed checkout, record its exit status immediately, and retain complete output. The core runner invokes seven suites in separate processes in both modes. Compare the report to the documented method counts:

| Suite | Expected per mode |
|---|---:|
| R01 | 17 |
| R02 | 16 |
| R03 | 30 |
| R03-repair | 9 |
| R04 | 17 |
| R05 | 14 |
| R06 | 26 |
| Core total | 129 |

The composition suite expects 17 methods per mode. The archived qualification contains 292 method executions across the two modes. The mutation harness expects eight detected mutants, not eight arbitrary crashes. Read [PUBLIC_QUALIFICATION.json](PUBLIC_QUALIFICATION.json) as a historical record; it is not your new run.

The v0.8.0 core runner accepts a matching unittest count line with exit zero without enforcing the exact expected count. Manually inspect the counts and completion footers and do not credit missing, skipped, incomplete or failed tests as a complete pass. The separate [R09 candidate](https://github.com/alia-june/hardwall-registry/tree/research/r09-regression-accounting) addresses this accounting gap, but is not merged into this baseline. Do not combine qualification reports from distinct snapshots as if they tested identical code.

## 8. Troubleshoot without bypassing controls

| Symptom | Appropriate response |
|---|---|
| Unexpected member or cache file | Recreate a clean checkout; use `-B` consistently. |
| Baseline digest mismatch | Preserve the affected copy and compare against trusted source; do not repin to suppress the refusal. |
| Platform not qualified | Use a reviewed Linux environment; do not remove OS guards. |
| Ledger refused | Check exact snapshot, schema, subject links, pins, sequence, evidence and expected head. Use synthetic examples. |
| Missing or conflicting claim | Keep it unresolved or conflicting; do not infer a pass or clearance. |
| Suite timeout or incomplete report | Retain the failure and rerun the affected reviewed suite; no partial credit. |
| External Trust unavailable | Expected for this preview; no local hash or reported claim substitutes for it. |

## 9. Apply the research method to another project

For a new project, prepare a separate requirements inventory outside the pinned example. Record an obstruction's observed context, affected scope, expected property, candidate capability, known limitations and supporting evidence. Preserve source identity and distinguish synthetic from supplied unauthenticated claims. Reconcile recurring needs before proposing a subsystem.

The public preview does not include a general ingestion CLI, provider registration service, automatic resolver or authorizing ledger writer. The above is a proposed manual workflow, not implemented automation. Do not modify the bundled pinned examples in place to simulate live decisions.

Review [README.md](README.md), [LIMITATIONS.md](LIMITATIONS.md), [NOTICE.md](NOTICE.md) and [SECURITY.md](SECURITY.md) before extending the project. An operator or independently authorized external system remains responsible for any real decision.
