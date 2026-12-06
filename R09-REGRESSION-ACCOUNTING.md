# R09 — Regression accounting hardening (candidate)

This standalone Hardwall Registry tranche changes only the root core regression runner and adds focused tests and evidence. It retains the v0.8.0 accounting-only posture, pinned `prior/` tree, composition engine, provider and decision semantics. No providers are qualified and no hardwalls are cleared.

## Finding and mitigation

The prior runner treats any matching `Ran N tests` text in combined stdout/stderr and a zero exit status as sufficient. It does not require the expected number of methods or the completion footer. A timeout also interrupts the report. R09 fixes the expected counts to the seven suites' published qualification counts (129 per mode), requires a unique unittest summary and plain OK footer on stderr, records incomplete runs without credit, and continues reporting the other suites. It refuses skipped/expected-failure footers rather than silently counting them as passes. A real change to suite coverage requires explicit count review.

## Reproduce

```sh
python -B test_regression_accounting.py
python -OB test_regression_accounting.py
python -B run_core_regression.py
python -B test_composition_registry.py
python -OB test_composition_registry.py
python -B meta_composition.py
```

Focused tests: 14 methods passed in each mode, 28 method executions. Tests include actual child execution, exact versus incorrect counts, and real timeout. Initial runner incorrectly rejected valid reports preceded by other unittest output; fixed multiline anchoring and reran both modes. Initial failed runs not credited. See `R09-RESULTS.json`.

## Qualification boundary

No fresh execution of the retained full registry suite was possible in this tranche because the local environment could not clone the public repository. Historical `PUBLIC_QUALIFICATION.json` remains unchanged and is not evidence of R09 full qualification. Run the full commands above in a clean checkout before merging. Text summary parsing assumes reviewed test code and cannot establish that a malicious child really executed the reported methods. Output capture remains unbounded; no adversarial sandbox or process-tree containment is claimed. R09 neither establishes trust nor executes providers. A reported test result remains an evidence claim.
