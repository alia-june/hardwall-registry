# Hardwall Registry

**An evidence-bound accounting instrument for architectural obstructions, recurring subsystem needs and reusable capabilities.**

*Record the obstruction. Preserve the evidence. Separate the claim from the authority.*

| Property | Current public source |
|---|---|
| Baseline | v0.8.0 public-preview candidate |
| Implementation | Python standard library; Python 3.13.5 on Linux x86_64 tested |
| Posture | Read-only accounting |
| License | MIT; upstream attribution retained |
| External Trust | Outside scope; interface unavailable |
| Production qualification | Not granted |

> **Research only.** This registry does not execute providers, authorize operations, authenticate issuers, or clear hardwalls. Run reviewed code with synthetic data in an unprivileged, disposable environment. A reported acceptance is a claim, not permission.

## Purpose

A project encountering a hardwall may need a capability that another project already requires. Rather than repeatedly inventing isolated workarounds, the registry records requirements, their occurrences, possible relationships, subsystem drafts and candidate capabilities. It then accounts for qualification and decision claims against the exact retained snapshot.

For example, two research instruments might both need independent evidence of a retained state. They can share a candidate subsystem category without establishing a common root cause, a common implementation, independent providers, or the sufficiency of either provider.

The intended workflow is to identify recurring needs and make the evidence inspectable. An operator or separately authorized system must make any actual decision outside the registry.

## What is represented?

| Concept | Meaning in the preview |
|---|---|
| Requirement | A recorded need or obstruction; not a proof that a particular implementation is required. |
| Occurrence | An instance of a requirement in a particular context. Repeated occurrences are accounting evidence. |
| Historical record | Retained example history with its own scope; the distributed records are synthetic adaptations. |
| Relationship | A recorded relationship between requirements or candidate capabilities, not an automatic equivalence. |
| Subsystem draft | A proposed grouping of related demands and capability links. |
| Capability candidate | A potential reusable instrument identified in a catalog. |
| Implementation pin | A recorded source identity. It does not establish successful execution, authenticity or provider independence. |
| Qualification claim | A reported pass, failure or unresolved outcome tied to a specific subject and evidence class. |
| Decision claim | A reported acceptance, refusal or hold tied to an earlier qualification claim. |
| Withdrawal claim | A recorded withdrawal of an eligible earlier claim. |
| External Trust | A separate dependency for independently established authenticity and authority. Not implemented here. |

## Quick start

Use a trusted Linux environment with Git and the tested Python version. No external Python packages are required. Network access is needed to obtain the source, not for the example runtime.

```sh
git clone https://github.com/alia-june/hardwall-registry.git
cd hardwall-registry
python --version
python -B registry_cli.py
```

For the bundled empty ledger, the report has these expected values:

| Report field | Expected |
|---|---:|
| requirement_count | 18 |
| subsystem_count | 12 |
| capability_candidate_count | 26 |
| implementation_pin_count | 5 |
| record_count | 0 |
| independent_provider_count | 0 |
| qualified_provider_count | 0 |
| cleared_hardwalls | 0 |
| production_clearance | false |

The 18 requirements include 11 illustrative historical hardwalls. These are synthetic examples adapted from prior research, not live project records. The capability inventory references a real public source catalog; see [NOTICE.md](NOTICE.md) for the exact source pin and attribution.

Start with [HOWTO.md](HOWTO.md) for the full walkthrough, external-ledger input, head comparison and synthetic claim experiments.

## Architecture

```text
requirements and occurrence accounting
               |
historical records and relationship review
               |
capability inventory and subsystem drafts
               |
qualification / decision / withdrawal claims
               |
        read-only composition
               |
    JSON accounting report or refusal

External Trust -------- separate, unavailable
Provider execution ---- outside scope
Authorization --------- outside scope
```

The reduced public preview preserves earlier implementation layers under `prior/`. The root guard verifies a locally pinned manifest and its 28 retained members before the composition layer imports the retained decision registry. This assumes trusted guard code, interpreter, import environment and stable directories. Local hashes are not independent authenticity guarantees.

The decision ledger binds its records to the exact context snapshot. Each record binds a requirement, candidate, subsystem, implementation blob, requirement and candidate digests, environment and scope. It also carries issuer text, evidence bytes and digest, disposition, related-record reference, sequence and preceding record digest. The chain can be compared with an independently retained expected head, but that comparison does not authenticate the issuer or prove the evidence true.

Composition reports contradictory active claims, withdrawn records and decisions whose supporting qualification has become stale. Evidence classes are kept separate. The report never promotes an acceptance claim into an actual clearance.

## Boundaries and interpretation

- Shared categories do not prove common cause or implementation equivalence.
- Source pins do not demonstrate successful operation or independent providers.
- A structurally valid claim may be false. An unpinned ledger may be truncated without detection.
- The default result has no authenticated external head; the External Trust interface is unavailable.
- No provider execution, operational admission, automatic recovery or production release is performed.

The exact security and environmental limits are documented in [LIMITATIONS.md](LIMITATIONS.md) and [SECURITY.md](SECURITY.md).

## Reproducing the evidence

```sh
python -B run_core_regression.py
python -B test_composition_registry.py
python -OB test_composition_registry.py
python -B meta_composition.py
```

The archived public qualification reports the following completed method counts per Python mode:

| Suite | Methods |
|---|---:|
| R01 — baseline registry | 17 |
| R02 — historical records | 16 |
| R03 — relationships | 30 |
| R03-repair | 9 |
| R04 — capability registry | 17 |
| R05 — subsystem registry | 14 |
| R06 — decision registry | 26 |
| Core total | 129 |
| Composition | 17 |
| Total per mode | 146 |

The ordinary and optimized modes account for 292 historical method executions. Eight deliberate composition mutants were detected. These are overlapping tests, not independent security certifications. See [PUBLIC_QUALIFICATION.json](PUBLIC_QUALIFICATION.json). The larger historical resource, containment, cleanup, evidence-binding and full hammer suites are excluded from this reduced distribution and were not rerun.

The mutation harness makes disposable source copies and executes reviewed test code. It is not a sandbox. Keep the nested paths intact and use `-B` to prevent bytecode cache files from violating the pinned inventory.

## Repository map

```text
README.md                    Project overview
HOWTO.md                     Practical walkthrough
registry_cli.py              Read-only command-line interface
baseline_guard.py            Local pinned baseline checks
composition_registry.py      Claim reconciliation and reporting
BASELINE.json                Manifest for retained prior/ members
prior/                       Decision and earlier implementation layers
run_core_regression.py       Core suite runner
test_composition_registry.py Composition and boundary tests
meta_composition.py          Disposable mutation checks
PUBLIC_QUALIFICATION.json    Archived preview qualification evidence
LIMITATIONS.md               Supported claims and open boundaries
SECURITY.md                  Safe evaluation and defect reporting
NOTICE.md                    Source provenance and upstream notices
LICENSE                      MIT license
```

## Development status

The [R09 regression-accounting candidate](https://github.com/alia-june/hardwall-registry/tree/research/r09-regression-accounting) is separate from this baseline. It tightens expected test counts and completion checks and records timeouts without credit. Its focused tests passed in both ordinary and optimized Python modes; the full retained regression has not yet been rerun on R09. It is not a qualified replacement for main.

This repository is publicly readable. Public visibility alone does not establish formal release approval, production admission or independent qualification. Historical publication and qualification records remain as recorded.

For proposed changes, preserve the original evidence and pinned members, state the precise affected claim, identify the acceptance criteria, and provide a minimal synthetic reproducer. See [SECURITY.md](SECURITY.md) before reporting a defect. Do not include sensitive data or operational evidence.

The newly authored registry code is MIT-licensed; upstream MIT notices are preserved as described in [NOTICE.md](NOTICE.md).
