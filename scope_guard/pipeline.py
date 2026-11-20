"""The Scope Guard pipeline.

Four stages were built, each aimed at a specific failure mode:

    1. decompose   instruction -> requirement checklist   (no diff shown)
    2. coverage    checklist x diff -> per-requirement status   (under-scope)
    3. attribution diff x checklist -> per-hunk explanation     (over-scope)
    4. adjudicate  everything -> the report a human reads

Only attribution + adjudicate ship by default. decompose/coverage measurably
hurt precision in every combination tested against eval/cases -- see
docs/CHANGELOG.md, iteration 3, and the `review()` docstring below. Each
stage can still be switched on independently for ablation -- see
eval/run_eval.py.
"""
import json
from dataclasses import dataclass, field
from typing import List, Optional

from . import prompts, schemas
from .runner import StageResult, run_stage
from .tools.parse_diff import parse_unified_diff


@dataclass
class ScopeReport:
    verdict: str
    findings: List[dict]
    requirements: List[dict] = field(default_factory=list)
    coverage: List[dict] = field(default_factory=list)
    attributions: List[dict] = field(default_factory=list)
    stages: List[StageResult] = field(default_factory=list)

    @property
    def cost_usd(self) -> float:
        return sum(s.cost_usd for s in self.stages)

    @property
    def session_ids(self) -> List[str]:
        return [s.session_id for s in self.stages if s.session_id]

    def to_dict(self) -> dict:
        return {
            "verdict": self.verdict,
            "findings": self.findings,
            "requirements": self.requirements,
            "coverage": self.coverage,
            "attributions": self.attributions,
            "stages": [
                {"name": s.name, "session_id": s.session_id, "cost_usd": s.cost_usd, "ok": s.ok}
                for s in self.stages
            ],
            "cost_usd": self.cost_usd,
        }


def _hunks_block(diff_text: str) -> str:
    """Deterministic tool output, computed here rather than by the agent."""
    return json.dumps(parse_unified_diff(diff_text), indent=2)


def review(instruction: str, diff_text: str, *, use_decompose=False,
           use_coverage=False, use_attribution=True, model="sonnet") -> ScopeReport:
    """Run the pipeline. Each stage can be switched off for ablation.

    Defaults are the empirically best configuration measured in
    eval/results/metrics.md (attribution + adjudicate), not the most
    elaborate one. An earlier hypothesis was that decompose + coverage
    (the requirement checklist) would improve under-scope detection; the
    ablation showed the opposite -- both actively raise the false-positive
    rate in every combination tested, including the full four-stage
    pipeline. See docs/CHANGELOG.md, iteration 5. Pass use_decompose=True
    and/or use_coverage=True to opt into the checklist output anyway (it
    is genuinely more readable), with that measured precision cost.
    """
    stages: List[StageResult] = []
    hunks = _hunks_block(diff_text)

    # -- Stage 1: requirements, from the instruction alone ------------------
    requirements = []
    if use_decompose:
        s1 = run_stage(
            "decompose",
            prompts.DECOMPOSE,
            f"Instruction:\n{instruction}",
            schemas.REQUIREMENTS_SCHEMA,
            model=model,
        )
        stages.append(s1)
        requirements = (s1.data or {}).get("requirements", [])

    # When decompose is off (the shipped default), attribution and adjudicate
    # still need to know what was asked for -- fall back to the raw
    # instruction rather than leaving them with nothing to check against.
    req_block = json.dumps(requirements, indent=2) if requirements else \
        f"(no formal checklist -- use the instruction directly)\n\n{instruction}"

    # -- Stage 2: coverage -- did every requirement land? -------------------
    coverage = []
    if use_coverage and use_decompose:
        s2 = run_stage(
            "coverage",
            prompts.COVERAGE,
            f"Requirements:\n```json\n{req_block}\n```\n\n"
            f"Diff:\n```diff\n{diff_text}\n```\n\n"
            f"Parsed hunks (file + line for every changed line):\n```json\n{hunks}\n```",
            schemas.COVERAGE_SCHEMA,
            model=model,
        )
        stages.append(s2)
        coverage = (s2.data or {}).get("coverage", [])

    # -- Stage 3: attribution -- why is each change here? -------------------
    attributions = []
    if use_attribution:
        s3 = run_stage(
            "attribution",
            prompts.ATTRIBUTION,
            f"Requirements:\n```json\n{req_block}\n```\n\n"
            f"Diff:\n```diff\n{diff_text}\n```\n\n"
            f"Parsed hunks (file + line for every changed line):\n```json\n{hunks}\n```",
            schemas.ATTRIBUTION_SCHEMA,
            model=model,
        )
        stages.append(s3)
        attributions = (s3.data or {}).get("attributions", [])

    # -- Stage 4: adjudicate ------------------------------------------------
    parts = [
        f"Instruction:\n{instruction}",
        f"Diff:\n```diff\n{diff_text}\n```",
        f"Parsed hunks:\n```json\n{hunks}\n```",
    ]
    if requirements:
        parts.append(f"Requirement checklist:\n```json\n{req_block}\n```")
    if coverage:
        parts.append(f"Coverage results:\n```json\n{json.dumps(coverage, indent=2)}\n```")
    if attributions:
        parts.append(
            f"Hunk attributions (explained_by null = no requirement asks for it):\n"
            f"```json\n{json.dumps(attributions, indent=2)}\n```"
        )

    s4 = run_stage(
        "adjudicate",
        prompts.ADJUDICATE,
        "\n\n".join(parts),
        schemas.REPORT_SCHEMA,
        model=model,
    )
    stages.append(s4)
    final = s4.data or {"verdict": "COMPLIANT", "findings": []}

    return ScopeReport(
        verdict=final.get("verdict", "COMPLIANT"),
        findings=final.get("findings", []),
        requirements=requirements,
        coverage=coverage,
        attributions=attributions,
        stages=stages,
    )


def review_baseline(instruction: str, diff_text: str, model="sonnet") -> ScopeReport:
    """The simple approach: one prompt, no decomposition, no tool output."""
    s = run_stage(
        "baseline",
        prompts.BASELINE,
        f"Instruction:\n{instruction}\n\nDiff:\n```diff\n{diff_text}\n```",
        schemas.REPORT_SCHEMA,
        model=model,
    )
    data = s.data or {"verdict": "COMPLIANT", "findings": []}
    return ScopeReport(
        verdict=data.get("verdict", "COMPLIANT"),
        findings=data.get("findings", []),
        stages=[s],
    )
