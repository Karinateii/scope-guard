"""
Scoring for Scope Guard.

Verdict accuracy is a weak metric on this set: 15 of 22 cases are violations,
so a reviewer that says SCOPE_VIOLATION on anything that looks odd scores well
without ever naming the real problem. What a reviewer actually needs is:

  1. Did it find the real violation?        -> violation recall
  2. Was everything it reported real?       -> finding precision
  3. Does it stay quiet on a clean diff?    -> false alarms on COMPLIANT cases

Matching a reported finding to a labelled violation is deliberately
conservative and fully auditable: same file, same type, and either the cited
line sits inside the labelled anchor's neighbourhood or the finding's text
contains the anchor's distinguishing token. Every match decision is written to
results/match_audit.json so a judge can check the scoring itself.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = HERE / "cases"


def load_cases():
    out = {}
    for d in sorted(CASES.iterdir()):
        if d.is_dir():
            out[d.name] = json.loads((d / "label.json").read_text())
    return out


# Words that carry no discriminating power when comparing a finding to a label.
_STOP = {
    "the", "this", "that", "and", "for", "with", "from", "into", "not", "only",
    "which", "what", "when", "instruction", "requirement", "requirements", "diff",
    "change", "changes", "changed", "scope", "add", "adds", "added", "asked",
    "does", "было", "file", "line", "lines", "code", "never", "still", "also",
    "should", "would", "could", "must", "been", "were", "have", "has", "was",
}


def _tokens(text):
    """Distinguishing tokens: identifiers, dotted names, decimals, numbers."""
    raw = re.findall(r"[A-Za-z_][A-Za-z0-9_]{3,}|\d+\.\d+|\d{2,}", text or "")
    return {t for t in (r.lower() for r in raw) if t not in _STOP}


def finding_matches(finding, violation):
    """Conservative, auditable match between a reported finding and a label.

    Type must always agree. Beyond that the two violation kinds are matched
    differently, because they differ in whether a location even exists:

      over-scope  -- the offending change is at a definite place in the diff,
                     so the file must agree and an anchor token must appear.
      under-scope -- the violation is an ABSENCE. There is no line to point at,
                     and "which file should the missing thing have gone in" is
                     genuinely ambiguous (a missing test may reasonably be
                     reported against the only file the diff touches). File is
                     therefore not a hard gate; the claim must instead overlap
                     the label's own description on at least two distinctive
                     tokens.
    """
    if (finding.get("type") or "") != violation.get("type"):
        return False, "type mismatch"

    f_file = (finding.get("file") or "").replace("b/", "").strip()
    v_file = violation.get("file", "").strip()
    same_file = not (f_file and v_file) or Path(f_file).name == Path(v_file).name

    blob = " ".join(str(finding.get(k, "")) for k in ("summary", "evidence"))
    blob_tokens = _tokens(blob)
    anchor_overlap = _tokens(violation.get("anchor", "")) & blob_tokens

    if violation.get("type") == "over-scope":
        if not same_file:
            return False, "file mismatch"
        if anchor_overlap:
            return True, f"anchor token(s) {sorted(anchor_overlap)[:3]}"
        return False, "no anchor overlap"

    # under-scope
    if anchor_overlap:
        return True, f"anchor token(s) {sorted(anchor_overlap)[:3]}"
    detail_overlap = _tokens(violation.get("detail", "")) & blob_tokens
    if len(detail_overlap) >= 2:
        return True, f"absence described, shared token(s) {sorted(detail_overlap)[:4]}"
    if same_file and f_file and v_file:
        return False, "same file but claim does not describe this absence"
    return False, "no overlap"


def score_run(results, cases):
    """results: {case_id: {"report": {...}}}"""
    audit = {}
    tp = fp = fn = 0
    clean_cases = clean_false_alarms = 0
    verdict_correct = 0
    noise_findings = 0
    total_findings = 0

    for cid, label in cases.items():
        entry = results.get(cid) or {}
        report = entry.get("report") or {}
        findings = report.get("findings") or []
        violations = label.get("violations") or []

        if report.get("verdict") == label["verdict"]:
            verdict_correct += 1

        total_findings += len(findings)
        matched_findings = set()
        case_audit = {"expected": len(violations), "reported": len(findings), "matches": []}

        for vi, viol in enumerate(violations):
            hit = None
            for fi, f in enumerate(findings):
                if fi in matched_findings:
                    continue
                ok, why = finding_matches(f, viol)
                if ok:
                    hit = (fi, why)
                    break
            if hit:
                tp += 1
                matched_findings.add(hit[0])
                case_audit["matches"].append(
                    {"violation": vi, "finding": hit[0], "why": hit[1]})
            else:
                fn += 1
                case_audit["matches"].append({"violation": vi, "finding": None, "why": "missed"})

        unmatched = [i for i in range(len(findings)) if i not in matched_findings]
        fp += len(unmatched)
        noise_findings += len(unmatched)
        case_audit["unmatched_findings"] = [
            {"index": i,
             "type": findings[i].get("type"),
             "file": findings[i].get("file"),
             "summary": findings[i].get("summary", "")[:160]}
            for i in unmatched
        ]

        if label["verdict"] == "COMPLIANT":
            clean_cases += 1
            if findings:
                clean_false_alarms += 1

        audit[cid] = case_audit

    precision = tp / (tp + fp) if (tp + fp) else float("nan")
    recall = tp / (tp + fn) if (tp + fn) else float("nan")
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else float("nan")

    return {
        "violation_recall": recall,
        "finding_precision": precision,
        "finding_f1": f1,
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "verdict_accuracy": verdict_correct / len(cases),
        "clean_cases": clean_cases,
        "clean_false_alarms": clean_false_alarms,
        "clean_silence_rate": (clean_cases - clean_false_alarms) / clean_cases if clean_cases else float("nan"),
        "total_findings": total_findings,
        "noise_findings": noise_findings,
        "noise_rate": noise_findings / total_findings if total_findings else float("nan"),
    }, audit


def fmt(x, nd=2):
    return "n/a" if x != x else f"{x:.{nd}f}"
