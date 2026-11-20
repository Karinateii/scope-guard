#!/usr/bin/env python3
"""
Parse a unified diff into structured, line-cited hunks.

Usage:
    python3 parse_diff.py <path-to-diff.patch>

Prints JSON to stdout: a list of hunks, each with the file path and the
added/removed lines annotated with their line numbers in the new file
(for additions) or old file (for removals), so a reviewer or agent can
cite "file:line" evidence instead of describing changes in prose.
"""
import json
import re
import sys


def parse_unified_diff(text):
    hunks = []
    current_file = None
    old_line = new_line = None

    for raw_line in text.splitlines():
        if raw_line.startswith("--- "):
            continue
        if raw_line.startswith("+++ "):
            current_file = raw_line[4:].split("\t")[0]
            if current_file.startswith("b/"):
                current_file = current_file[2:]
            continue

        hunk_header = re.match(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@", raw_line)
        if hunk_header:
            old_line = int(hunk_header.group(1))
            new_line = int(hunk_header.group(2))
            hunks.append({"file": current_file, "added": [], "removed": []})
            continue

        if not hunks:
            continue

        if raw_line.startswith("+") and not raw_line.startswith("+++"):
            hunks[-1]["added"].append({"line": new_line, "text": raw_line[1:]})
            new_line += 1
        elif raw_line.startswith("-") and not raw_line.startswith("---"):
            hunks[-1]["removed"].append({"line": old_line, "text": raw_line[1:]})
            old_line += 1
        elif raw_line.startswith(" "):
            old_line += 1
            new_line += 1

    return hunks


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)

    with open(sys.argv[1], "r", encoding="utf-8") as f:
        text = f.read()

    print(json.dumps(parse_unified_diff(text), indent=2))


if __name__ == "__main__":
    main()
