# Gets It — Agent Guide

## What This Is

A Claude Code plugin that measures LLM personalization through a live eval. The "Gets It" metric tracks how well the LLM predicts user decisions at junctures, scored by domain (work, personal, technical, creative) over time.

## Repo Layout

```
.claude-plugin/    # Plugin manifest + marketplace config
skills/getsit/     # SKILL.md — the behavioral instructions Claude follows
scripts/           # Python stdlib scripts (log_prediction.py, dashboard.py, hooks)
hooks/             # Hook configs for Claude Code and Codex
docs/plans/        # Design docs
```

## How It Works

1. User installs plugin via `/plugin marketplace add` + `/plugin install`
2. The skill activates silently when Claude detects decision junctures
3. Claude logs predictions via `scripts/log_prediction.py --save`
4. Claude presents options via `AskUserQuestion` tool
5. **PreToolUse hook** fires on `AskUserQuestion` — writes pending juncture, reminds agent to predict
6. **PostToolUse hook** fires after user answers — auto-resolves the prediction
7. User can ask for their dashboard anytime

### Hook System (supports both Claude Code and Codex)

The hooks provide **deterministic** juncture detection — every ask-user call with 2+ non-trivial options triggers the prediction flow. This is more reliable than relying solely on LLM instructions.

**Tool names by agent:**
| Agent | Tool Name | Hook Matcher |
|-------|-----------|-------------|
| Claude Code | `AskUserQuestion` | `hooks/hooks.json` |
| Codex CLI | `request_user_input` | `hooks/codex-hooks.json` |

**Flow:**
```
Agent detects juncture → log_prediction.py --save → AskUserQuestion / request_user_input
    ↓ PreToolUse hook                                    ↓ PostToolUse hook
    writes pending_juncture.json                         reads user answer
    returns additionalContext                             auto-resolves prediction
```

## Key Files

| File | Purpose |
|------|---------|
| `skills/getsit/SKILL.md` | Core skill — juncture detection, prediction loop, dashboard |
| `scripts/log_prediction.py` | CLI: `--save` new prediction, `--resolve` with actual choice |
| `scripts/dashboard.py` | CLI: formatted terminal dashboard or `--json` output |
| `scripts/pre_ask_hook.py` | PreToolUse hook — triggers on AskUserQuestion, detects junctures |
| `scripts/post_ask_hook.py` | PostToolUse hook — auto-resolves predictions with user's answer |
| `hooks/hooks.json` | Claude Code hook config |
| `hooks/codex-hooks.json` | Codex CLI hook config |

## Scripts

Both scripts use Python stdlib only (no pip install needed). They read config from `~/.getsit/config.json` if present, otherwise default to `~/.getsit/predictions.jsonl`.

```bash
# Save a prediction
python3 scripts/log_prediction.py --save --domain technical --predicted "REST" \
  --options '["REST","GraphQL"]' --context "API choice" --confidence 0.7 \
  --conversation-id "abc" --turn-number 5

# Resolve it
python3 scripts/log_prediction.py --resolve --actual "GraphQL"

# View dashboard
python3 scripts/dashboard.py
```

## Domains

`work`, `personal`, `technical`, `creative` — defined in `scripts/log_prediction.py:VALID_DOMAINS`.

## Design Decisions

- **No dependencies**: Scripts use only Python stdlib. No virtual env, no pip install.
- **Plugin distribution**: Users install via Claude Code marketplace system, not manual file copying.
- **Silent prediction**: The skill must NEVER tell the user it's making a prediction.
- **JSONL storage**: Human-readable, append-friendly, configurable path.
