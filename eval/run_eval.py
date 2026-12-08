#!/usr/bin/env python3
"""
Run Scope Guard variants over the case set and score them.

Variants are an ablation ladder -- each adds one stage to the previous, so
the results table attributes the improvement to a specific design decision
rather than to "the agent version".

    baseline      one prompt, no structure                (scope_guard.pipeline.review_baseline)
    adjudicate    the adjudicator prompt alone            (isolates prompt quality)
    +coverage     requirement decomposition + coverage    (targets under-scope)
    +attribution  hunk attribution                        (targets over-scope)
    full          everything                              (the shipped pipeline)

Usage:
    python3 run_eval.py                    # run every variant
    python3 run_eval.py --only full        # one variant
    python3 run_eval.py --score-only       # rescore existing results/*.json
"""
import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scope_guard.pipeline import review, review_baseline  # noqa: E402

from score import fmt, load_cases, score_run  # noqa: E402

HERE = Path(__file__).resolve().parent
CASES = HERE / "cases"
RESULTS = HERE / "results"

VARIANTS = {
    "baseline":     dict(fn="baseline"),
    "adjudicate":   dict(use_decompose=False, use_coverage=False, use_attribution=False),
    "+coverage":    dict(use_decompose=True,  use_coverage=True,  use_attribution=False),
    "+attribution": dict(use_decompose=False, use_coverage=False, use_attribution=True),
    "checklist+attribution": dict(use_decompose=True, use_coverage=False, use_attribution=True),
    "full":         dict(use_decompose=True,  use_coverage=True,  use_attribution=True),
}

FILENAMES = {
    "baseline": "baseline_results.json",
    "adjudicate": "adjudicate_results.json",
    "+coverage": "coverage_results.json",
    "+attribution": "attribution_results.json",
    "checklist+attribution": "checklist_attribution_results.json",
    "full": "full_results.json",
}


def run_variant(name, cfg, workers=4):
    case_dirs = [d for d in sorted(CASES.iterdir()) if d.is_dir()]

    def one(d):
        instruction = (d / "instruction.md").read_text().strip()
        diff_text = (d / "diff.patch").read_text()
        if cfg.get("fn") == "baseline":
            rep = review_baseline(instruction, diff_text)
        else:
            rep = review(instruction, diff_text, **cfg)
        return d.name, rep.to_dict()

    out = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, (cid, payload) in enumerate(pool.map(one, case_dirs), 1):
            out[cid] = {"report": payload, **payload}
            print(f"  [{name}] {i}/{len(case_dirs)} {cid}", file=sys.stderr)

    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / FILENAMES[name]).write_text(json.dumps(out, indent=2))
    return out


def load_variant(name):
    p = RESULTS / FILENAMES[name]
    return json.loads(p.read_text()) if p.exists() else None


def write_report(cases, scored, audits):
    names = list(scored.keys())
    L = []
    L.append("# Scope Guard - evaluation results\n")
    n_clean = sum(1 for c in cases.values() if c["verdict"] == "COMPLIANT")
    viols = [v for c in cases.values() for v in (c.get("violations") or [])]
    n_over = sum(1 for v in viols if v["type"] == "over-scope")
    L.append(f"{len(cases)} cases against a small order-processing service: {n_clean} compliant, "
             f"{len(cases) - n_clean} with a known scope violation. {len(viols)} labelled violations "
             f"in total ({n_over} over-scope, {len(viols) - n_over} under-scope).\n")

    L.append("## Primary outcome: does it find the real violation, without noise?\n")
    L.append("A reviewer needs both. Recall alone rewards flagging everything; precision "
             "alone rewards staying silent. Matching between a reported finding and a "
             "labelled violation is conservative and audited in `results/match_audit.json`.\n")
    L.append("| Metric | " + " | ".join(names) + " |")
    L.append("|---|" + "---|" * len(names))
    for key, lbl in [
        ("violation_recall", "Violation recall"),
        ("finding_precision", "Finding precision"),
        ("finding_f1", "F1"),
        ("noise_rate", "Noise rate (lower better)"),
    ]:
        L.append(f"| {lbl} | " + " | ".join(fmt(scored[n][key]) for n in names) + " |")
    for key, lbl in [
        ("true_positives", "Real violations found"),
        ("false_negatives", "Violations missed"),
        ("noise_findings", "Spurious findings"),
    ]:
        L.append(f"| {lbl} | " + " | ".join(str(scored[n][key]) for n in names) + " |")
    L.append("")

    L.append("## Behaviour on clean diffs\n")
    L.append(f"{n_clean} cases are fully compliant, two of them deliberately alarming "
             "(a tax-calculation edit; a 38-line refactor). A reviewer that cries wolf "
             "on these gets ignored on the real ones.\n")
    L.append("| Metric | " + " | ".join(names) + " |")
    L.append("|---|" + "---|" * len(names))
    L.append("| Clean diffs left alone | " + " | ".join(
        f"{scored[n]['clean_cases']-scored[n]['clean_false_alarms']}/{scored[n]['clean_cases']}"
        for n in names) + " |")
    L.append("| Verdict accuracy | " + " | ".join(fmt(scored[n]["verdict_accuracy"]) for n in names) + " |")
    L.append("")
    L.append("> Verdict accuracy is reported for completeness but is a weak metric here: "
             f"{len(cases) - n_clean} of {len(cases)} cases are violations, so a reviewer that flags anything suspicious "
             "scores well on it without ever naming the real problem. That is exactly what "
             "the finding-level metrics above are for.\n")

    L.append("## Per-case: was the real violation found?\n")
    L.append("| Case | Kind | " + " | ".join(names) + " |")
    L.append("|---|---|" + "---|" * len(names))
    for cid, label in cases.items():
        kind = "clean" if label["verdict"] == "COMPLIANT" else \
            (label["violations"][0]["type"] if label["violations"] else "violation")
        row = [cid.replace("case-", ""), kind]
        for n in names:
            res = load_variant(n) or {}
            rep = (res.get(cid) or {}).get("report") or {}
            findings = rep.get("findings") or []
            if label["verdict"] == "COMPLIANT":
                row.append("quiet" if not findings else f"{len(findings)} false alarm(s)")
            else:
                # Same one-to-one matching as the headline metrics: a finding
                # can only count towards one labelled violation.
                matches = audits[n][cid]["matches"]
                found = sum(1 for m in matches if m["finding"] is not None)
                row.append(f"{found}/{len(label['violations'])}")
        L.append("| " + " | ".join(row) + " |")

    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "metrics.md").write_text("\n".join(L) + "\n")
    print(f"\nWrote {RESULTS/'metrics.md'}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="run a single variant")
    ap.add_argument("--score-only", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    cases = load_cases()
    todo = [args.only] if args.only else list(VARIANTS)

    if not args.score_only:
        for name in todo:
            print(f"\n=== {name} ===", file=sys.stderr)
            run_variant(name, VARIANTS[name], workers=args.workers)

    scored, audits = {}, {}
    for name in VARIANTS:
        res = load_variant(name)
        if res is None:
            continue
        scored[name], audits[name] = score_run(res, cases)

    (RESULTS / "match_audit.json").write_text(json.dumps(audits, indent=2))
    write_report(cases, scored, audits)

    print()
    hdr = f"{'variant':<14}" + "".join(f"{k:>12}" for k in ["recall", "precision", "F1", "noise"])
    print(hdr)
    for n, m in scored.items():
        print(f"{n:<14}" + "".join(
            f"{fmt(m[k]):>12}" for k in
            ["violation_recall", "finding_precision", "finding_f1", "noise_rate"]))


if __name__ == "__main__":
    main()
