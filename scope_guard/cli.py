#!/usr/bin/env python3
"""
scope-guard -- check that a code change matches the instruction that produced it.

Typical use, reviewing what an agent just committed against the ticket it was
given:

    scope-guard --instruction-file ticket.md --git-range HEAD~1..HEAD
    scope-guard --instruction "Add retry to the webhook sender" --staged

Exit codes make it usable as a merge gate:

    0  the change matches its instruction
    1  scope violation found
    2  could not run the review

Reads a diff from git, a file, or stdin. Writes a Markdown report to stdout
(or --out), and a short summary to stderr.
"""
import argparse
import subprocess
import sys
from pathlib import Path

from .pipeline import review, review_baseline
from .report import render_markdown, render_terminal


def _git_diff(args) -> str:
    if args.git_range:
        cmd = ["git", "diff", "--unified=3", args.git_range]
    elif args.staged:
        cmd = ["git", "diff", "--unified=3", "--staged"]
    else:
        cmd = ["git", "diff", "--unified=3"]
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=args.repo)
    if proc.returncode != 0:
        sys.exit(f"scope-guard: git diff failed: {proc.stderr.strip()}")
    return proc.stdout


def _load_diff(args) -> str:
    if args.diff_file:
        return Path(args.diff_file).read_text()
    if args.stdin:
        return sys.stdin.read()
    return _git_diff(args)


def _load_instruction(args) -> str:
    if args.instruction_file:
        return Path(args.instruction_file).read_text().strip()
    return (args.instruction or "").strip()


def build_parser():
    p = argparse.ArgumentParser(
        prog="scope-guard",
        description="Check that a code change matches the instruction that produced it.",
    )
    src = p.add_argument_group("what was asked for")
    src.add_argument("--instruction", help="the instruction text")
    src.add_argument("--instruction-file", help="file containing the instruction")

    d = p.add_argument_group("what was changed")
    d.add_argument("--git-range", help="a git range, e.g. HEAD~1..HEAD or main..feature")
    d.add_argument("--staged", action="store_true", help="review staged changes")
    d.add_argument("--diff-file", help="read the diff from a file")
    d.add_argument("--stdin", action="store_true", help="read the diff from stdin")
    d.add_argument("--repo", default=".", help="repository path (default: cwd)")

    o = p.add_argument_group("output")
    o.add_argument("--out", help="write the Markdown report here (default: stdout)")
    o.add_argument("--quiet", action="store_true", help="summary only, no Markdown report")
    o.add_argument("--baseline", action="store_true",
                   help="use the single-prompt baseline instead of the full pipeline")
    o.add_argument("--model", default="sonnet")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)

    instruction = _load_instruction(args)
    if not instruction:
        sys.exit("scope-guard: need --instruction or --instruction-file")

    diff_text = _load_diff(args)
    if not diff_text.strip():
        print("scope-guard: empty diff, nothing to review", file=sys.stderr)
        return 0

    source = args.diff_file or args.git_range or ("staged" if args.staged else "working tree")

    try:
        report = (review_baseline if args.baseline else review)(
            instruction, diff_text, model=args.model
        )
    except Exception as exc:  # noqa: BLE001 - CLI boundary
        print(f"scope-guard: review failed: {exc}", file=sys.stderr)
        return 2

    print(render_terminal(report), file=sys.stderr)

    if not args.quiet:
        markdown = render_markdown(report, instruction, source=source)
        if args.out:
            Path(args.out).write_text(markdown)
            print(f"scope-guard: report written to {args.out}", file=sys.stderr)
        else:
            print(markdown)

    return 0 if report.verdict == "COMPLIANT" else 1


if __name__ == "__main__":
    sys.exit(main())
