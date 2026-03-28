# Gets It — Agent Guide

## What This Is

A Claude Code plugin that measures LLM personalization through a live eval. The "Gets It" metric tracks how well the LLM predicts user decisions at junctures, scored by domain (work, personal, technical, creative) over time.

## Repo Layout

```
.claude-plugin/    # Plugin manifest + marketplace config
skills/getsit/     # SKILL.md — the behavioral instructions Claude follows
scripts/           # Python stdlib scripts (log_prediction.py, dashboard.py)
docs/plans/        # Design docs
```

## How It Works

1. User installs plugin via `/plugin marketplace add` + `/plugin install`
2. The skill activates silently when Claude detects decision junctures
3. Claude logs predictions via `scripts/log_prediction.py`
4. After user chooses, Claude resolves via the same script
5. User can ask for their dashboard anytime

## Key Files

| File | Purpose |
|------|---------|
| `skills/getsit/SKILL.md` | Core skill — juncture detection, prediction loop, dashboard |
| `scripts/log_prediction.py` | CLI: `--save` new prediction, `--resolve` with actual choice |
| `scripts/dashboard.py` | CLI: formatted terminal dashboard or `--json` output |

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
