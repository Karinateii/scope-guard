"""Headless Claude Code invocation for one pipeline stage.

Design note -- no stage gets a shell.

Version 1 of this project let the agent invoke the diff parser itself via
Bash, scoped with `--allowedTools "Bash(python3 <path> *)"`. That scoping is
not enforced under `--permission-mode bypassPermissions`: the agent got full
shell access and used it to read files outside the case it was reviewing
(see docs/CHANGELOG.md). The fix here is not a tighter permission string.
The harness runs the parser itself, deterministically, and injects the
result into the prompt, so no stage needs a shell at all and there is no
escape to scope in the first place. Tool output also stops being a source
of run-to-run variance.
"""
import json
import subprocess
import time
from dataclasses import dataclass
from typing import Optional

NO_TOOLS = "Bash Read Write Edit Grep Glob WebFetch WebSearch Task TodoWrite NotebookEdit"

# Concurrent headless `claude -p` calls occasionally fail transiently (empty
# stderr, non-zero exit) under load -- observed during a 5-way parallel eval
# run. Retried rather than failing the whole batch; each attempt is a fresh,
# independent call, so a retry cannot leak state between cases.
MAX_ATTEMPTS = 3
RETRY_BACKOFF_S = 3


@dataclass
class StageResult:
    name: str
    data: Optional[dict]
    session_id: Optional[str]
    cost_usd: float
    raw: Optional[str]
    attempts: int = 1

    @property
    def ok(self) -> bool:
        return self.data is not None


def run_stage(name, system_prompt, user_prompt, schema, model="sonnet", timeout=240):
    """Run one stage headlessly with a fixed output schema and no tools.

    Retries up to MAX_ATTEMPTS on transient CLI failure (non-zero exit or a
    result that doesn't parse as the required schema).
    """
    cmd = [
        "claude", "-p", user_prompt,
        "--system-prompt", system_prompt,
        "--json-schema", json.dumps(schema),
        "--disallowedTools", NO_TOOLS,
        "--output-format", "json",
        "--model", model,
    ]

    last_err = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            if proc.returncode != 0:
                last_err = f"exit {proc.returncode}: {proc.stderr[-1500:]}"
                raise RuntimeError(last_err)

            envelope = json.loads(proc.stdout)
            raw = envelope.get("result")

            data = None
            if isinstance(raw, str):
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError:
                    pass

            if data is None:
                last_err = f"result did not parse as JSON: {str(raw)[:300]}"
                raise RuntimeError(last_err)

            return StageResult(
                name=name,
                data=data,
                session_id=envelope.get("session_id"),
                cost_usd=envelope.get("total_cost_usd") or 0.0,
                raw=raw,
                attempts=attempt,
            )
        except (RuntimeError, subprocess.TimeoutExpired, json.JSONDecodeError) as exc:
            last_err = last_err or str(exc)
            if attempt < MAX_ATTEMPTS:
                time.sleep(RETRY_BACKOFF_S * attempt)
                continue
            raise RuntimeError(
                f"stage {name} failed after {MAX_ATTEMPTS} attempts: {last_err}"
            ) from exc
