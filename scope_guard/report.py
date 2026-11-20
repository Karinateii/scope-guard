"""Render a ScopeReport as something a human wants to read."""

TICK = {"satisfied": "[x]", "partial": "[~]", "missing": "[ ]"}


def render_markdown(report, instruction: str, source: str = "") -> str:
    lines = []
    verdict = report.verdict
    banner = "PASS - change matches its instruction" if verdict == "COMPLIANT" \
        else "FAIL - change does not match its instruction"

    lines.append(f"# Scope review: {banner}")
    if source:
        lines.append(f"\n**Reviewing:** `{source}`")
    lines.append("")

    if report.findings:
        over = [f for f in report.findings if f.get("type") == "over-scope"]
        under = [f for f in report.findings if f.get("type") == "under-scope"]
        bits = []
        if over:
            bits.append(f"{len(over)} change{'s' if len(over) != 1 else ''} nobody asked for")
        if under:
            bits.append(f"{len(under)} requirement{'s' if len(under) != 1 else ''} not met")
        lines.append(f"**{' and '.join(bits)}.**\n")

        for i, f in enumerate(report.findings, 1):
            loc = f.get("file", "?")
            if f.get("line"):
                loc += f":{f['line']}"
            kind = "Did more than asked" if f.get("type") == "over-scope" \
                else "Did less than asked"
            conf = f.get("confidence")
            conf_note = f" _(confidence: {conf})_" if conf else ""
            lines.append(f"### {i}. {kind} - `{loc}`{conf_note}")
            lines.append(f"\n{f.get('summary','')}\n")
            lines.append(f"> {f.get('evidence','')}\n")
    else:
        lines.append("Every requirement in the instruction is implemented, and every "
                     "change in the diff traces back to one of them.\n")

    if report.requirements:
        lines.append("## Requirement checklist\n")
        status_by_id = {c.get("requirement_id"): c for c in report.coverage}
        for req in report.requirements:
            cov = status_by_id.get(req["id"], {})
            status = cov.get("status", "?")
            mark = TICK.get(status, "[?]")
            loc = ""
            if cov.get("file"):
                loc = f" - `{cov['file']}"
                loc += f":{cov['line']}`" if cov.get("line") else "`"
            lines.append(f"- {mark} **{req['id']}** ({req.get('kind','change')}) "
                         f"{req['text']}{loc}")
        lines.append("")

    unexplained = [a for a in report.attributions if not a.get("explained_by")]
    if report.attributions:
        lines.append("## Change attribution\n")
        lines.append(f"{len(report.attributions) - len(unexplained)} of "
                     f"{len(report.attributions)} changes trace to a requirement.\n")
        if unexplained:
            for a in unexplained:
                loc = a.get("file", "?")
                if a.get("line"):
                    loc += f":{a['line']}"
                lines.append(f"- **unexplained** `{loc}` - {a.get('change','')}")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def render_terminal(report) -> str:
    """Compact output for a CI log."""
    out = []
    if report.verdict == "COMPLIANT":
        out.append("PASS  scope review: change matches its instruction")
    else:
        out.append(f"FAIL  scope review: {len(report.findings)} finding(s)")
    for f in report.findings:
        loc = f.get("file", "?")
        if f.get("line"):
            loc += f":{f['line']}"
        tag = "over-scope " if f.get("type") == "over-scope" else "under-scope"
        out.append(f"  [{tag}] {loc}  {f.get('summary','')}")
    return "\n".join(out)
