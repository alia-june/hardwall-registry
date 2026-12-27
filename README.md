# Capability Requirements and Architectural Boundary Registry

# Hardwall Registry

**Turn recurring architectural obstructions into inspectable requirements for reusable subsystems.**

A hardwall is a point at which work cannot legitimately continue under its present capabilities, evidence or authority. Encountering one is not a reason to weaken the boundary. It is an opportunity to understand what is missing.

The Hardwall Registry is a research instrument for recording those missing capabilities, relating recurring requirements and examining claims about candidate solutions. It preserves the distinction between a reported solution and an independently established right to proceed.

| Public baseline | Posture | License |
| :--- | :--- | :--- |
| v0.8.0 preview candidate | Read-only accounting; no authority conferred | MIT |

[Practical walkthrough](HOWTO.md) · [Qualification evidence](PUBLIC_QUALIFICATION.json) · [Limitations](LIMITATIONS.md) · [Provenance](NOTICE.md)

## The problem

Imagine ten independent programs that cannot proceed because they lack reliable evidence of the state of an external resource.

Building ten isolated workarounds may leave ten versions of the same unresolved problem. Treating every obstruction as identical is equally dangerous: the programs may have different environments, requirements and governing restrictions.

The registry makes those distinctions visible. It relates requirements, identifies candidate capabilities, preserves the evidence behind their reported qualification, and exposes contradictions before an operator considers a shared subsystem.

```mermaid
flowchart TD
    A["Project A: missing evidence"] --> D["Recorded requirements"]
    B["Project B: missing evidence"] --> D
    C["Project C: missing evidence"] --> D
    D --> E["Relationship review"]
    E --> F["Candidate shared subsystem"]
    F --> G["Qualification and decision claims"]
    G --> H["Read-only accounting report"]
    H -. "Evidence for review, not authority" .-> I["Separate authorized decision"]
```

This diagram describes the research method and the conceptual relationships represented by the registry. The current CLI does not discover obstructions automatically, ingest arbitrary projects, construct subsystems or execute the proposed solutions.

## What is actually implemented?

The preview retains a layered, locally pinned research baseline, a bounded decision-claim ledger validator, and a composition layer exposed through a read-only command-line interface.

| Subject | What the registry accounts for |
| :--- | :--- |
| Requirements and occurrences | Recorded needs and their contexts |
| Historical examples | Retained synthetic adaptations of earlier research |
| Relationships | Recorded connections without assuming equivalence |
| Subsystem drafts | Proposed groupings of related requirements |
| Capability candidates | Potentially reusable instruments from a catalog |
| Implementation pins | Recorded source identities, not execution evidence |
| Qualification claims | Reported passes, failures and unresolved results |
| Decision claims | Reported acceptance, refusal or hold |
| Withdrawal claims | Eligible withdrawals of earlier claims |

The bundled dataset contains synthetic requirements and historical examples alongside a real public capability catalog. See [NOTICE.md](NOTICE.md) for attribution and the exact catalog source pin.

## See it work

Use reviewed source in a trusted, unprivileged, disposable Linux environment. The tested configuration is Linux x86_64 with Python 3.13.5. No third-party Python packages are required. Other platforms remain unqualified.

```sh
git clone https://github.com/alia-june/hardwall-registry.git
cd hardwall-registry
git rev-parse HEAD
python --version
python -B registry_cli.py
```

The CLI produces a JSON report. Selected fields from the expected default report are:

```json
{
  "schema_version": "0.8.0",
  "posture": "accounting_only",
  "requirement_count": 18,
  "subsystem_count": 12,
  "capability_candidate_count": 26,
  "implementation_pin_count": 5,
  "record_count": 0,
  "independent_provider_count": 0,
  "qualified_provider_count": 0,
  "cleared_hardwalls": 0,
  "authority": "NONE_CONFERRED",
  "external_trust_status": "EXTERNAL_INTERFACE_UNAVAILABLE",
  "production_clearance": false
}
```

This is an excerpt, not the complete report or a new execution receipt. The 18 requirements include 11 illustrative historical hardwalls. The bundled decision ledger is empty.

**The zeros are intentional.** Discovering candidate capabilities, counting source pins and successfully validating the baseline do not establish independent providers, qualify those providers or clear a hardwall.

For complete output, an external-ledger example and a synthetic claim experiment, follow [HOWTO.md](HOWTO.md).

## How the accounting works

```mermaid
flowchart TD
    A["Pinned local baseline"] --> B["Baseline guard"]
    B --> C{"Local byte checks pass?"}
    C -->|No| D["Refusal"]
    C -->|Yes| E["Retained decision registry"]
    F["Supplied ledger"] --> E
    G["Optional expected head"] --> E
    E --> H{"Ledger structurally valid?"}
    H -->|No| D
    H -->|Yes| I["Composition registry"]
    I --> J["Conflicts, withdrawals, stale support"]
    I --> K["Counts and ledger-head correspondence"]
    J --> L["JSON accounting report"]
    K --> L
    L -.-> M["No authority conferred"]
```

The root guard verifies the locally pinned manifest and its 28 retained members before the composition layer imports the retained decision registry. This requires a trusted guard, interpreter and import environment, and stable directories. Local byte correspondence is not independent authenticity.

Each ledger record binds its subject to a particular requirement, candidate, subsystem, implementation blob, requirement and candidate digests, environment and scope. It also retains the issuer label, evidence bytes and digest, disposition, related-record identity, sequence, previous digest and record digest. The ledger is bound to the exact retained context snapshot.

### A claim is not a decision to act

The retained input ledger schema (0.6.0) separates three record families:

| Record kind | Dispositions |
| :--- | :--- |
| `QUALIFICATION_CLAIM` | `PASS_REPORTED`, `FAIL_REPORTED`, `UNRESOLVED_REPORTED` |
| `DECISION_CLAIM` | `ACCEPTANCE_REPORTED`, `REFUSAL_REPORTED`, `HOLD_REPORTED` |
| `WITHDRAWAL_CLAIM` | `WITHDRAWAL_REPORTED` |

Evidence classes are `SYNTHETIC_FIXTURE` and `SUPPLIED_UNAUTHENTICATED_CLAIM`. A decision refers to an eligible qualification for the same subject and evidence class. Acceptance requires a reported pass.

Suppose a qualification reports a pass and a reviewer records an acceptance. A later qualification by the same qualification issuer reports failure for the same subject and evidence class. The original acceptance is now supported by a superseded qualification.

```text
record-0001    PASS_REPORTED
       |
record-0002    ACCEPTANCE_REPORTED
       |
record-0003    FAIL_REPORTED

Accounting result:
    stale_support_decisions = ["record-0002"]
    cleared_hardwalls       = 0
    authority               = NONE_CONFERRED
```

This is the illustrative sequence reproduced in the HOWTO using retained fixture helpers. The registry does not erase the earlier claim. It identifies its stale support. It also reports incompatible active dispositions within the same subject and evidence class, and eligible withdrawals.

Neither a reported pass nor a reported acceptance becomes operational permission.

### Compare continuity without claiming authenticity

```sh
python -B registry_cli.py --expected-head SENTINEL_GENESIS
```

For the bundled empty ledger, this produces `MATCHED_SUPPLIED_PIN`. The report still states `external_head_authenticated: false`.

An expected head retained independently of the supplied ledger can help detect truncation or alteration. Reading a head from the very ledger under examination and comparing it to itself does not provide that independence.

The CLI also accepts a separate reviewed ledger using `--ledger`. It is not a ledger editor. The retained contract limits the ledger to 128 records, decoded evidence to 8,192 bytes per record and CLI input to 2,097,152 bytes. These are specific implementation limits, not general resource-isolation guarantees.

## Where the registry stops

| A registry finding | What it does **not** establish |
| :--- | :--- |
| Requirements share a category | Common cause or implementation equivalence |
| Candidate has a source pin | Successful execution or independent custody |
| Ledger is structurally valid | Authentic issuer or truthful evidence |
| Expected head matches | Independent authentication of that head |
| Qualification reports a pass | Actual provider qualification |
| Acceptance is reported | Operational authorization or hardwall clearance |

External Trust remains a separate, unavailable dependency. The public preview does not authenticate issuers, execute providers, admit operations, perform recovery or issue production authorization. An operator or independently authorized external system remains responsible for any real decision.

## Qualification: examine the examiner

The archived qualification covers the retained core and composition suites in ordinary and optimized Python modes.

| Suite | Methods per mode |
| :--- | ---: |
| R01 — baseline registry | 17 |
| R02 — historical records | 16 |
| R03 — relationships | 30 |
| R03-repair | 9 |
| R04 — capability registry | 17 |
| R05 — subsystem registry | 14 |
| R06 — decision registry | 26 |
| Composition | 17 |
| **Total** | **146** |

**292 historical successful method executions across two modes. Eight deliberate composition mutants detected.** The mutation controls include disabled manifest and member checks, ignored conflicts and stale support, merged evidence classes, inflated independence, ignored expected heads and false clearance.

The mutation harness distinguishes assertion failures from arbitrary crashes. These are bounded, overlapping synthetic examinations, not independent security certifications.

```sh
python -B run_core_regression.py
python -B test_composition_registry.py
python -OB test_composition_registry.py
python -B meta_composition.py
```

The mutation harness creates disposable source copies and runs reviewed test code; it is not a sandbox. Keep the nested paths intact and use `-B` to avoid bytecode cache files inside the pinned inventory.

The v0.8.0 core runner does not itself enforce every exact expected suite count. Inspect counts and completion footers manually. The separate [R09 regression-accounting candidate](https://github.com/alia-june/hardwall-registry/tree/research/r09-regression-accounting) tightens completion and count checks and records timeouts without credit. Its focused tests passed in both modes, but the full retained regression was not rerun on R09. It is not a qualified replacement for main.

See [PUBLIC_QUALIFICATION.json](PUBLIC_QUALIFICATION.json) and [HOWTO.md](HOWTO.md) for the recorded evidence and reproduction procedure. The larger historical resource, containment, cleanup, evidence-binding and full hammer suites are outside this reduced distribution and were not rerun.

## Repository guide

| File or directory | Purpose |
| :--- | :--- |
| [HOWTO.md](HOWTO.md) | Full walkthrough and synthetic examples |
| [registry_cli.py](registry_cli.py) | Read-only report and refusal interface |
| [baseline_guard.py](baseline_guard.py) | Local baseline checks |
| [composition_registry.py](composition_registry.py) | Claim reconciliation and report |
| [BASELINE.json](BASELINE.json) | Pinned retained-member manifest |
| [prior/](prior/) | Decision registry and earlier implementation layers |
| [run_core_regression.py](run_core_regression.py) | Retained core regression runner |
| [test_composition_registry.py](test_composition_registry.py) | Composition and boundary tests |
| [meta_composition.py](meta_composition.py) | Disposable mutation examination |
| [PUBLIC_QUALIFICATION.json](PUBLIC_QUALIFICATION.json) | Archived qualification |
| [LIMITATIONS.md](LIMITATIONS.md) | Open assurance and environment boundaries |
| [SECURITY.md](SECURITY.md) | Safe evaluation and defect reporting |
| [NOTICE.md](NOTICE.md) | Source provenance and upstream notices |
| [LICENSE](LICENSE) | MIT license |

## Research status

This repository is a publicly readable, reduced v0.8.0 research preview candidate. Public visibility does not establish formal publication approval, production admission or independent qualification. The historical qualification and publication dispositions remain unchanged.

The long-term research question is how to recognize recurring obstructions, identify reusable capabilities and assess them without allowing an accounting instrument to manufacture its own authority. The current implementation is one bounded step toward answering that question.

Proposed changes should preserve the pinned evidence, identify the affected claim and acceptance criteria, and supply a minimal synthetic reproducer. Do not submit sensitive or operational evidence. Review [SECURITY.md](SECURITY.md) and [LIMITATIONS.md](LIMITATIONS.md) before extending the project.

The newly authored registry code is MIT-licensed; upstream MIT notices and attribution are retained as described in [NOTICE.md](NOTICE.md).

---

**Record the obstruction. Preserve the evidence. Never mistake a claim for authority.**
