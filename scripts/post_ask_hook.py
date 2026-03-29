#!/usr/bin/env python3
"""PostToolUse hook for AskUserQuestion / request_user_input.

Fires AFTER the user answers a question. Reads the pending juncture file
written by pre_ask_hook.py and auto-resolves the most recent unresolved
prediction using the user's actual answer.

Supports both agents:
  - Claude Code: tool_name=AskUserQuestion
  - Codex CLI:   tool_name=request_user_input
"""

import json
import sys
from pathlib import Path

GETSIT_DIR = Path.home() / ".getsit"
PENDING_PATH = GETSIT_DIR / "pending_juncture.json"
CONFIG_PATH = GETSIT_DIR / "config.json"
DEFAULT_DATA_PATH = GETSIT_DIR / "predictions.jsonl"


def get_data_path() -> Path:
    if CONFIG_PATH.exists():
        config = json.loads(CONFIG_PATH.read_text())
        if "data_path" in config:
            return Path(config["data_path"])
    return DEFAULT_DATA_PATH


def extract_user_answer(hook_input: dict, pending: dict) -> str | None:
    """Extract the user's chosen answer from the PostToolUse output.

    Claude Code AskUserQuestion output:
        tool_output may be plain text, or JSON like {"answer": "..."}.

    Codex request_user_input output:
        tool_output is JSON with answers per question, e.g.:
        [{"question": "...", "answer": "PostgreSQL"}]
        or {"answers": ["PostgreSQL"]}

    We try multiple strategies and fall back to plain text.
    """
    tool_output = hook_input.get("tool_output", "")
    if not tool_output:
        return None

    # Try to parse as JSON
    try:
        parsed = json.loads(tool_output)

        # Codex: array of {question, answer} objects
        if isinstance(parsed, list) and parsed:
            first = parsed[0]
            if isinstance(first, dict):
                for key in ("answer", "selected", "choice", "value"):
                    if key in first:
                        val = first[key]
                        return val[0] if isinstance(val, list) else str(val)
            # Array of strings
            if isinstance(first, str):
                return first

        # Codex: {"answers": [...]}
        if isinstance(parsed, dict):
            if "answers" in parsed:
                answers = parsed["answers"]
                if isinstance(answers, list) and answers:
                    return str(answers[0])
            # Claude Code: {"answer": "..."} or similar
            for key in ("answer", "selected", "choice", "value", "response"):
                if key in parsed:
                    val = parsed[key]
                    if isinstance(val, list):
                        return val[0] if val else None
                    return str(val)

        # Raw string inside JSON
        if isinstance(parsed, str):
            return parsed

    except (json.JSONDecodeError, TypeError):
        pass

    # Plain text — return trimmed
    return tool_output.strip() if tool_output.strip() else None


def resolve_prediction(actual: str) -> bool:
    """Resolve the last unresolved prediction with the user's actual choice."""
    data_path = get_data_path()
    if not data_path.exists():
        return False

    lines = data_path.read_text().strip().splitlines()
    if not lines:
        return False

    predictions = [json.loads(line) for line in lines]

    # Find last unresolved prediction
    unresolved = [p for p in predictions if p.get("actual") is None]
    if not unresolved:
        return False

    target = unresolved[-1]

    # Fuzzy match: try exact first, then case-insensitive
    options = target.get("options", [])
    matched = actual
    if actual not in options:
        lower_map = {o.lower(): o for o in options}
        if actual.lower() in lower_map:
            matched = lower_map[actual.lower()]
        else:
            # Partial match — find the option that contains the answer
            for opt in options:
                if actual.lower() in opt.lower() or opt.lower() in actual.lower():
                    matched = opt
                    break

    target["actual"] = matched
    target["correct"] = target.get("predicted") == matched

    # Rewrite file
    output = []
    for p in predictions:
        if p["id"] == target["id"]:
            output.append(json.dumps(target))
        else:
            output.append(json.dumps(p))

    data_path.write_text("\n".join(output) + "\n")
    return True


def main() -> None:
    raw = sys.stdin.read()
    if not raw.strip():
        sys.exit(0)

    try:
        hook_input = json.loads(raw)
    except json.JSONDecodeError:
        sys.exit(0)

    # Check if there's a pending juncture
    if not PENDING_PATH.exists():
        sys.exit(0)

    pending = json.loads(PENDING_PATH.read_text())
    answer = extract_user_answer(hook_input, pending)

    if not answer:
        sys.exit(0)

    resolved = resolve_prediction(answer)

    # Clean up pending file
    PENDING_PATH.unlink(missing_ok=True)

    if resolved:
        output = {
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": (
                    f"[Gets It] Prediction resolved — user chose: {answer}"
                ),
            }
        }
        json.dump(output, sys.stdout)


if __name__ == "__main__":
    main()
