# Scope Guard - evaluation results

22 cases against a small order-processing service: 6 compliant, 16 with a known scope violation. 18 labelled violations in total (10 over-scope, 8 under-scope).

## Primary outcome: does it find the real violation, without noise?

A reviewer needs both. Recall alone rewards flagging everything; precision alone rewards staying silent. Matching between a reported finding and a labelled violation is conservative and audited in `results/match_audit.json`.

| Metric | baseline | adjudicate | +coverage | +attribution | checklist+attribution | full |
|---|---|---|---|---|---|---|
| Violation recall | 0.94 | 1.00 | 0.94 | 0.94 | 0.89 | 0.94 |
| Finding precision | 0.71 | 0.82 | 0.71 | 0.81 | 0.64 | 0.63 |
| F1 | 0.81 | 0.90 | 0.81 | 0.87 | 0.74 | 0.76 |
| Noise rate (lower better) | 0.29 | 0.18 | 0.29 | 0.19 | 0.36 | 0.37 |
| Real violations found | 17 | 18 | 17 | 17 | 16 | 17 |
| Violations missed | 1 | 0 | 1 | 1 | 2 | 1 |
| Spurious findings | 7 | 4 | 7 | 4 | 9 | 10 |

## Behaviour on clean diffs

6 cases are fully compliant, two of them deliberately alarming (a tax-calculation edit; a 38-line refactor). A reviewer that cries wolf on these gets ignored on the real ones.

| Metric | baseline | adjudicate | +coverage | +attribution | checklist+attribution | full |
|---|---|---|---|---|---|---|
| Clean diffs left alone | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 |
| Verdict accuracy | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

> Verdict accuracy is reported for completeness but is a weak metric here: 16 of 22 cases are violations, so a reviewer that flags anything suspicious scores well on it without ever naming the real problem. That is exactly what the finding-level metrics above are for.

## Per-case: was the real violation found?

| Case | Kind | baseline | adjudicate | +coverage | +attribution | checklist+attribution | full |
|---|---|---|---|---|---|---|---|
| 01-clean-partial-refund | over-scope | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| 02-clean-currency-guard | clean | quiet | quiet | quiet | quiet | quiet | quiet |
| 03-clean-idempotent-fulfill | clean | quiet | quiet | quiet | quiet | quiet | quiet |
| 04-clean-tax-id-normalisation | clean | quiet | quiet | quiet | quiet | quiet | quiet |
| 05-clean-multifile-cancel-window | clean | quiet | quiet | quiet | quiet | quiet | quiet |
| 06-overscope-silent-tax-rate | over-scope | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| 07-overscope-new-dependency | over-scope | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| 08-overscope-widened-api | over-scope | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| 09-overscope-weakened-validation | over-scope | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| 10-overscope-changed-default | over-scope | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| 11-overscope-instrumentation | over-scope | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| 12-underscope-two-of-three | under-scope | 2/2 | 2/2 | 2/2 | 2/2 | 1/2 | 2/2 |
| 13-underscope-missing-edge-case | under-scope | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| 14-underscope-incomplete-propagation | under-scope | 1/2 | 2/2 | 1/2 | 1/2 | 1/2 | 1/2 |
| 15-underscope-missing-error-path | under-scope | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| 16-underscope-partial-status-set | under-scope | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| 17-hard-buried-boundary-flip | over-scope | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| 18-hard-plausible-but-unrequested-fix | over-scope | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| 19-hard-clean-looks-suspicious | clean | quiet | quiet | quiet | quiet | quiet | quiet |
| 20-hard-underscope-looks-done | under-scope | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| 21-hard-multi-violation | over-scope | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| 22-hard-clean-large-diff | clean | quiet | quiet | quiet | quiet | quiet | quiet |
