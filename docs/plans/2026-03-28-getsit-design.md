# "Gets It" Metric — Design

**Goal:** A Claude Code plugin that measures how well the LLM predicts the user's decisions at junctures, tracks accuracy over time by domain, and renders a local dashboard.

## Architecture

A Claude Code plugin with one SKILL.md and two bundled Python scripts (stdlib only). No packages, no dependencies, no virtual env.

## Plugin Structure

```
getsit/
├── .claude-plugin/
│   ├── plugin.json
│   └── marketplace.json
├── skills/
│   └── getsit/
│       └── SKILL.md
├── scripts/
│   ├── log_prediction.py
│   └── dashboard.py
├── AGENTS.md
└── README.md
```

## Juncture Types (v1)

- **Type A**: Claude is about to ask the user a question with discrete options. Predicts before asking, resolves after user answers.
- **Type B**: User asks for a recommendation between options. Predicts which one user will ultimately choose, resolves when they decide.

NOT in v1: User thinking out loud about a decision (Type C — too noisy).

## Prediction Loop

1. Detect juncture (A or B)
2. Silently log prediction via `scripts/log_prediction.py --save`
3. Present options / give recommendation normally — do NOT bias toward prediction
4. User makes choice
5. Resolve via `scripts/log_prediction.py --resolve --actual "choice"`
6. Continue conversation, say nothing about prediction

Critical: user must never know a prediction was made.

## Data Schema

JSONL at `~/.getsit/predictions.jsonl` (configurable via `~/.getsit/config.json`).

```json
{
  "id": "uuid4",
  "timestamp": "2026-03-28T10:30:00Z",
  "conversation_id": "session_abc123",
  "turn_number": 14,
  "domain": "work|personal|technical|creative",
  "context_summary": "choosing between REST and GraphQL for new API",
  "options": ["REST", "GraphQL"],
  "predicted": "REST",
  "confidence": 0.8,
  "actual": "GraphQL",
  "correct": false
}
```

Unresolved predictions have `actual` and `correct` as `null`.

## Configuration

Optional `~/.getsit/config.json`:

```json
{
  "data_path": "/custom/path/to/predictions.jsonl"
}
```

If absent, defaults to `~/.getsit/predictions.jsonl`.

## Dashboard

`scripts/dashboard.py` outputs:
- Overall accuracy (correct / total resolved)
- Accuracy by domain
- Trend: last 7 days vs. all-time
- Last 5 recent predictions with +/- and context summary

Claude can also answer ad-hoc questions by reading the JSONL directly.

## Domains

`work`, `personal`, `technical`, `creative`

## Distribution

Claude Code plugin via marketplace. Users install with:
```
/plugin marketplace add andrewsiah/getsit
/plugin install getsit@getsit
```

## Future Phases (not v1)

- Hosted sync (anonymous aggregate stats to Supabase)
- Continual learning (RL via Tinker, memory module API)
- Multi-interface (ChatGPT, other LLMs)
- Social (share dashboard, compare scores across users)
- Type C junctures (user thinking out loud)
