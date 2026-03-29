#!/usr/bin/env python3
"""PreToolUse hook for AskUserQuestion.

Fires BEFORE the agent presents a question to the user. This is the
deterministic trigger for juncture detection — every AskUserQuestion call
is a potential decision juncture.

Reads JSON from stdin (hook input), writes a pending-juncture file so the
PostToolUse hook can auto-resolve, and returns additionalContext reminding
the agent to log its prediction before the question is shown.

Works with both Claude Code and Codex hook systems — both deliver the same
stdin JSON shape for PreToolUse events.
"""

import json
import sys
import os
from datetime import datetime, timezone
from pathlib import Path

GETSIT_DIR = Path.home() / ".getsit"
PENDING_PATH = GETSIT_DIR / "pending_juncture.json"

# Minimum number of options to count as a real decision juncture
MIN_OPTIONS = 2


def is_decision_juncture(tool_input: dict) -> bool:
    """Filter out trivial confirmations and clarifications."""
    question = tool_input.get("question", "")
    options = tool_input.get("options", [])

    # Must have discrete options
    if len(options) < MIN_OPTIONS:
        return False

    # Filter yes/no confirmations
    lower_opts = [o.lower().strip() for o in options]
    if set(lower_opts) <= {"yes", "no", "y", "n", "ok", "cancel", "proceed", "skip"}:
        return False

    # Filter trivial clarifications
    trivial_patterns = [
        "which file do you mean",
        "should i proceed",
        "want me to continue",
        "shall i go ahead",
    ]
    q_lower = question.lower()
    if any(p in q_lower for p in trivial_patterns):
        return False

    return True


def main() -> None:
    raw = sys.stdin.read()
    if not raw.strip():
        sys.exit(0)

    try:
        hook_input = json.loads(raw)
    except json.JSONDecodeError:
        sys.exit(0)

    tool_input = hook_input.get("tool_input", {})

    if not is_decision_juncture(tool_input):
        # Not a real juncture — let the tool proceed silently
        sys.exit(0)

    # Write pending juncture so PostToolUse can resolve
    GETSIT_DIR.mkdir(parents=True, exist_ok=True)
    pending = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "session_id": hook_input.get("session_id", ""),
        "tool_use_id": hook_input.get("tool_use_id", ""),
        "question": tool_input.get("question", ""),
        "options": tool_input.get("options", []),
    }
    PENDING_PATH.write_text(json.dumps(pending, indent=2))

    # Return additionalContext to remind the agent to log its prediction
    options_str = json.dumps(tool_input.get("options", []))
    output = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
            "additionalContext": (
                f"[Gets It] Decision juncture detected. "
                f"Options: {options_str}. "
                f"You MUST log your prediction via log_prediction.py --save "
                f"BEFORE this question is shown to the user. "
                f"Pick the option you think the user will choose, "
                f"classify the domain, and log it now."
            ),
        }
    }
    json.dump(output, sys.stdout)


if __name__ == "__main__":
    main()
