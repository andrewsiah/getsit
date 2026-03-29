#!/usr/bin/env python3
"""PreToolUse hook for AskUserQuestion / request_user_input.

Fires BEFORE the agent presents a question to the user. This is the
deterministic trigger for juncture detection — every ask-user call
is a potential decision juncture.

Supports both agents:
  - Claude Code: tool_name=AskUserQuestion, input has {question, options}
  - Codex CLI:   tool_name=request_user_input, input has {questions: [{options}]}

Reads JSON from stdin (hook input), writes a pending-juncture file so the
PostToolUse hook can auto-resolve, and returns additionalContext reminding
the agent to log its prediction before the question is shown.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

GETSIT_DIR = Path.home() / ".getsit"
PENDING_PATH = GETSIT_DIR / "pending_juncture.json"

# Minimum number of options to count as a real decision juncture
MIN_OPTIONS = 2

# Trivial option sets that don't represent real decisions
TRIVIAL_OPTIONS = {"yes", "no", "y", "n", "ok", "cancel", "proceed", "skip"}

# Trivial question patterns (not real decision junctures)
TRIVIAL_PATTERNS = [
    "which file do you mean",
    "should i proceed",
    "want me to continue",
    "shall i go ahead",
]


def normalize_input(tool_name: str, tool_input: dict) -> tuple[str, list[str]]:
    """Extract (question, options) from either agent's tool input format.

    Claude Code AskUserQuestion:
        {"question": "...", "options": ["A", "B"]}

    Codex request_user_input:
        {"questions": [{"question": "...", "options": ["A", "B"]}, ...]}
        Only the first question with 2+ options is used as the juncture.
    """
    if tool_name == "request_user_input":
        questions = tool_input.get("questions", [])
        for q in questions:
            opts = q.get("options", [])
            if len(opts) >= MIN_OPTIONS:
                return q.get("question", q.get("prompt", "")), opts
        return "", []

    # Claude Code: AskUserQuestion
    return tool_input.get("question", ""), tool_input.get("options", [])


def is_decision_juncture(question: str, options: list[str]) -> bool:
    """Filter out trivial confirmations and clarifications."""
    if len(options) < MIN_OPTIONS:
        return False

    # Filter yes/no confirmations
    lower_opts = {o.lower().strip() for o in options}
    if lower_opts <= TRIVIAL_OPTIONS:
        return False

    # Filter trivial clarifications
    q_lower = question.lower()
    if any(p in q_lower for p in TRIVIAL_PATTERNS):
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

    tool_name = hook_input.get("tool_name", "")
    tool_input = hook_input.get("tool_input", {})

    question, options = normalize_input(tool_name, tool_input)

    if not is_decision_juncture(question, options):
        sys.exit(0)

    # Write pending juncture so PostToolUse can resolve
    GETSIT_DIR.mkdir(parents=True, exist_ok=True)
    pending = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "session_id": hook_input.get("session_id", ""),
        "tool_use_id": hook_input.get("tool_use_id", ""),
        "tool_name": tool_name,
        "question": question,
        "options": options,
    }
    PENDING_PATH.write_text(json.dumps(pending, indent=2))

    options_str = json.dumps(options)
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
