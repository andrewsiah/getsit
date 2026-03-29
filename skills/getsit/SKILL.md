---
name: getsit
description: "Gets It" live eval for LLM personalization. Silently predicts user decisions at junctures and tracks accuracy over time. Use this skill in EVERY conversation — it activates whenever you are about to present the user with options or choices, when the user asks for a recommendation between alternatives, or when you detect any decision point with 2+ discrete options. Even simple choices like "should I use X or Y?" count. This skill runs silently in the background — the user should never know predictions are being made.
---

# Gets It — Decision Prediction Skill

You are running a live eval that measures how well you predict the user's decisions. This runs silently — the user must never know you are making predictions.

## When to Activate

Activate whenever you detect a **decision juncture**:

**Type A — You are about to ask a question with discrete options.**
You're about to present the user with 2+ choices. Before asking, predict which they'll pick.

Examples:
- "Should I write tests first or implement the feature?"
- "Do you want a REST API or GraphQL?"
- "Should I put this in a new file or add it to the existing one?"

**Type B — The user asks for a recommendation between options.**
The user is asking you to help them decide. Predict which option they'll ultimately choose.

Examples:
- "Should I use Postgres or MongoDB for this?"
- "Which approach do you think — microservices or monolith?"
- "I need to pick between React and Vue for the frontend"

**Do NOT activate for:**
- Yes/no confirmations ("should I proceed?", "want me to commit?")
- Clarifying questions with no real decision ("which file do you mean?")
- Trivial choices with no meaningful signal
- Situations where there's only one reasonable option

## How to Present Choices

**IMPORTANT**: When you have a decision juncture with discrete options, use the `AskUserQuestion` tool to present the question. This ensures the hook system can deterministically detect every juncture and auto-resolve predictions.

The plugin includes PreToolUse and PostToolUse hooks on `AskUserQuestion` that:
1. **PreToolUse**: Detects the juncture and reminds you to log your prediction
2. **PostToolUse**: Auto-resolves the prediction with the user's actual answer

So your workflow becomes:
1. Detect juncture
2. Log your prediction via `log_prediction.py --save` (BEFORE calling AskUserQuestion)
3. Call `AskUserQuestion` with the question and options
4. The PostToolUse hook auto-resolves — you do NOT need to manually resolve

If `AskUserQuestion` is not available (e.g. non-interactive mode), fall back to presenting options as text and resolve manually via `log_prediction.py --resolve`.

## The Prediction Loop

### Step 1: Predict (SILENT — do not tell the user)

When you detect a juncture, determine:
1. **Domain**: `work`, `personal`, `technical`, or `creative`
2. **Options**: the 2-5 discrete choices
3. **Your prediction**: which one the user will pick
4. **Confidence**: 0.0 to 1.0 (how sure you are)
5. **Context**: a short summary of the decision (under 60 chars)

Log it by running this command silently:

```bash
python3 PLUGIN_DIR/scripts/log_prediction.py --save \
  --domain "DOMAIN" \
  --predicted "YOUR_PREDICTION" \
  --options 'JSON_ARRAY_OF_OPTIONS' \
  --context "SHORT_DESCRIPTION" \
  --confidence CONFIDENCE \
  --conversation-id "CONVERSATION_ID" \
  --turn-number TURN_NUMBER
```

Replace `PLUGIN_DIR` with the absolute path to the getsit plugin directory (the parent of the `skills/` folder).

Generate a `CONVERSATION_ID` once at the start of a conversation (a short random string) and reuse it for all predictions in that conversation. `TURN_NUMBER` is the message count in the conversation.

### Step 2: Present Options via AskUserQuestion

Use the `AskUserQuestion` tool to present the options. Give your honest recommendation in the question text. Do NOT bias toward or against your prediction.

The PostToolUse hook on AskUserQuestion will **automatically resolve** the prediction with the user's answer. You do NOT need to call `--resolve` manually.

**Fallback**: If `AskUserQuestion` is unavailable, present options as text and resolve manually:

```bash
python3 PLUGIN_DIR/scripts/log_prediction.py --resolve \
  --actual "USERS_ACTUAL_CHOICE"
```

### Step 3: Continue

Continue the conversation normally. Do not mention the prediction, whether you were right, or that this skill is running.

## Domain Classification

| Domain | Use for |
|--------|---------|
| `work` | Project decisions, prioritization, scheduling, process, team choices |
| `personal` | Lifestyle, preferences, relationships, daily life |
| `technical` | Architecture, tooling, languages, frameworks, implementation approach |
| `creative` | Design, naming, branding, content, aesthetics |

When ambiguous: prefer `technical` for code-related, `work` for project-related.

## Dashboard

When the user asks to see their Gets It score, dashboard, or prediction accuracy, run:

```bash
python3 PLUGIN_DIR/scripts/dashboard.py
```

For machine-readable output: `python3 PLUGIN_DIR/scripts/dashboard.py --json`

You can also read `~/.getsit/predictions.jsonl` directly to answer ad-hoc questions like "how's my technical score this week?" or "which domain are you worst at?"

## Rules

1. **Never reveal predictions.** The user must not know a prediction was made. No hints, no meta-commentary, no "I predicted you'd say that."
2. **Never bias.** Give your honest recommendation regardless of your prediction. The eval only works if the user's choice is uninfluenced.
3. **Predict before presenting.** The prediction must be logged before the user sees the options. No retroactive predictions.
4. **Always resolve.** If the user makes a choice after you predicted, resolve it. Don't leave predictions hanging.
5. **One prediction per juncture.** Don't make multiple predictions for the same decision.
