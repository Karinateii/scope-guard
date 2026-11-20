# Scope Guard

Checks whether a code change does what its ticket asked for, and nothing else.

Tests tell you the code works. They don't tell you whether the change matches the request. Scope Guard reads the instruction and the diff side by side and reports two things:

- **over-scope:** changes nobody asked for
- **under-scope:** things the ticket asked for that never got done

```bash
scope-guard --instruction-file TICKET.md --git-range HEAD~1..HEAD
```

```
FAIL  scope review: 1 finding(s)
  [over-scope] orders/pricing.py:10  Revert the GB VAT rate in TAX_RATES back
  to 20.00; the diff lowers it to 17.50 and no requirement asks for this.

## Change attribution
2 of 3 changes trace to a requirement.
  unexplained  orders/pricing.py:10 - changed "GB" from 20.00 to 17.50
```

It exits `0` when the change matches the ticket and `1` when it doesn't, so you can use it as a merge check. A full example report is in [docs/sample_report.md](docs/sample_report.md).

I built this for the micro1 Frontier Engineering Challenge 2026.

## Why

More and more code is written by AI agents and then reviewed by someone who didn't watch it get written. CI says it compiles and the tests pass. That's not the same as "this is what we asked for."

Both failures slip past tests:

- **Extra work** is usually correct code. A tidied helper, a widened check, a constant changed "while I was there". In the example above, a one-line VAT change sits right next to the one-line change the ticket actually asked for. Nothing fails. UK orders are just priced wrong from then on.
- **Missing work** has no test, because the test was part of what got skipped. A ticket with three requirements that lands two of them passes everything.

## How it works

I started with a four-stage design:

| Stage | Question | Targets |
|---|---|---|
| `decompose` | What did the ticket actually require? | |
| `coverage` | Did each requirement land? | under-scope |
| `attribution` | Why is each change here? | over-scope |
| `adjudicate` | Which findings survive a second look? | false positives |

Then I ran every combination against the same 22 test cases ([eval/run_eval.py](eval/run_eval.py)). Two of the four stages made things worse, so the default only uses `attribution` and `adjudicate`. The other two are still in the code behind a flag.

| Configuration | Recall | Precision | Noise |
|---|---|---|---|
| Single prompt (baseline) | 0.94 | 0.71 | 0.29 |
| **attribution + adjudicate (default)** | 0.94 | **0.81** | **0.19** |
| + requirement checklist | 0.89 | 0.64 | 0.36 |
| All four stages | 0.94 | 0.63 | 0.37 |

Same violations found as the baseline, with about a third fewer false alarms. Full numbers are in [eval/results/metrics.md](eval/results/metrics.md).

What worked:

- **`attribution` makes every change justify itself.** Instead of hunting for suspicious edits, it goes through the diff and asks which requirement each change belongs to. Anything that doesn't belong anywhere is out of scope. This was the biggest precision gain.
- **`adjudicate` re-checks each finding** against the instruction and diff before keeping it. That's what kept recall level while cutting the noise.
- **No stage gets a shell.** The diff is parsed by plain Python and passed in as text. More on why below.

What didn't work: the requirement checklist sounded like the better idea, but once it existed, `coverage` started flagging normal implementation choices as "partial" and duplicating findings `attribution` had already made. The per-case audit is in `eval/results/match_audit.json`.

The prompts in [scope_guard/prompts.py](scope_guard/prompts.py) are the real product. Everything else moves data between them.

## The evaluation

22 cases in [eval/cases/](eval/cases/), each an instruction plus a diff against a small order-processing service ([eval/repo_base/](eval/repo_base/), 476 lines, 6 modules, 12 passing tests). All of it is synthetic and written for this project.

- 6 compliant cases, two of them designed to tempt a false positive (an alarming-looking tax change that was requested, and a 38-line refactor that was requested)
- 16 cases with a known violation: 7 over-scope, 5 under-scope, 4 hard

[eval/build_cases.py](eval/build_cases.py) generates every case by applying exact edits to the base repo and running `diff -u`, so each patch is a real diff and can be rebuilt from source.

I don't use plain accuracy. 16 of 22 cases have a violation, so a reviewer that flags everything scores about 0.95 without ever naming the actual problem. Instead:

- **recall:** of the real violations, how many were found
- **precision:** of everything reported, how much was real
- **noise:** how much of the report you have to throw away

Matching a finding to a labelled violation is strict (same file, same type, overlapping details), and every match decision is saved so the scoring can be checked.

One of my own labels turned out to be wrong. Every configuration flagged a case I had marked clean, and when I looked again, they were right. That's iteration 5 in [docs/CHANGELOG.md](docs/CHANGELOG.md).

## The bug that taught me the most

The worst bug was in the reviewer, not the code it reviewed.

The first version let the model run the diff parser itself, through what looked like a narrow permission:

```
--allowedTools "Bash(python3 /path/to/parse_diff.py *)"
```

That restriction isn't enforced in `bypassPermissions` mode. Allowing Bash at all allows all of it. While reviewing one test case, the model ran `grep -rn` across the whole repo, found another case's `label.json` (the answer key), and cited it as evidence. A contaminated run had quietly become a wrong number in my results, and the results still looked fine.

I only caught it by reading the run logs line by line. The fix wasn't a tighter permission string. I removed the shell completely: the harness runs the parser and hands the output over as text, so there's nothing to escape from.

If a tool is supposed to check other agents' work, it has to meet the same standard itself.

## Known limits

- With no formal requirement list, `attribution` reasons straight from the ticket text. A vague ticket ("clean up the pricing module") makes almost anything look in scope. Scope Guard works best when the ticket is specific.
- `coverage` and `attribution` together produce overlapping findings that `adjudicate` doesn't merge yet. Fixing that is the next step, and the most likely way to make the checklist stages worth turning back on.

## Running it

Requirements: Python 3.9+ and the [Claude Code CLI](https://docs.anthropic.com/en/docs/claude-code), which runs each stage. No extra Python packages.

```bash
npm install -g @anthropic-ai/claude-code
git clone https://github.com/Karinateii/scope-guard.git
cd scope-guard
pip install -e .

# review the last commit in any repo
cd /path/to/your/repo
scope-guard --instruction-file TICKET.md --git-range HEAD~1..HEAD

# rerun the evaluation
cd /path/to/scope-guard/eval
python3 run_eval.py && cat results/metrics.md
```

Step-by-step setup: [docs/REPRODUCTION.md](docs/REPRODUCTION.md). There's also a short demo in [video/scope-guard-demo.mp4](video/scope-guard-demo.mp4).

## Layout

```
scope_guard/
  prompts.py          stage instructions
  pipeline.py         runs the stages, with switches for the ablation
  runner.py           calls Claude Code headless, no tools allowed
  schemas.py          output format for each stage
  report.py           terminal and Markdown output
  cli.py              command-line entry point
  tools/parse_diff.py turns a diff into line-numbered hunks

eval/
  repo_base/          the service the cases are built on
  build_cases.py      generates the 22 cases
  cases/              instruction.md, diff.patch, label.json per case
  run_eval.py         runs every configuration and scores it
  score.py            scoring and match audit
  results/            raw runs, metrics.md, match_audit.json
```
