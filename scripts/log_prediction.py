#!/usr/bin/env python3
"""Log and resolve predictions for the Gets It metric.

Usage:
  Save a prediction:
    python log_prediction.py --save --domain technical --predicted "REST" \
      --options '["REST","GraphQL"]' --context "API design" --confidence 0.7 \
      --conversation-id "abc123" --turn-number 14

  Resolve the last unresolved prediction:
    python log_prediction.py --resolve --actual "GraphQL"
"""

import argparse
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

CONFIG_PATH = Path.home() / ".getsit" / "config.json"
DEFAULT_DATA_PATH = Path.home() / ".getsit" / "predictions.jsonl"

VALID_DOMAINS = {"work", "personal", "technical", "creative"}

_data_path_override: Path | None = None


def get_data_path() -> Path:
    if _data_path_override:
        return _data_path_override
    if CONFIG_PATH.exists():
        config = json.loads(CONFIG_PATH.read_text())
        if "data_path" in config:
            return Path(config["data_path"])
    return DEFAULT_DATA_PATH


def save_prediction(args: argparse.Namespace) -> None:
    data_path = get_data_path()
    data_path.parent.mkdir(parents=True, exist_ok=True)

    if args.domain not in VALID_DOMAINS:
        print(f"Error: domain must be one of {VALID_DOMAINS}")
        raise SystemExit(1)

    options = json.loads(args.options)
    if args.predicted not in options:
        print(f"Error: predicted '{args.predicted}' not in options {options}")
        raise SystemExit(1)

    prediction = {
        "id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "conversation_id": args.conversation_id or "",
        "turn_number": args.turn_number,
        "domain": args.domain,
        "context_summary": args.context,
        "options": options,
        "predicted": args.predicted,
        "confidence": args.confidence,
        "actual": None,
        "correct": None,
    }

    with data_path.open("a") as f:
        f.write(json.dumps(prediction) + "\n")

    print(f"Saved prediction {prediction['id']}")


def resolve_prediction(args: argparse.Namespace) -> None:
    data_path = get_data_path()
    if not data_path.exists():
        print("Error: no predictions file found")
        raise SystemExit(1)

    lines = data_path.read_text().strip().splitlines()
    predictions = [json.loads(line) for line in lines]

    # Find last unresolved prediction
    unresolved = [p for p in predictions if p["actual"] is None]
    if not unresolved:
        print("Error: no unresolved predictions to resolve")
        raise SystemExit(1)

    target = unresolved[-1]
    target["actual"] = args.actual
    target["correct"] = target["predicted"] == args.actual

    # Rewrite file with resolved prediction
    output = []
    for p in predictions:
        if p["id"] == target["id"]:
            output.append(json.dumps(target))
        else:
            output.append(json.dumps(p))

    data_path.write_text("\n".join(output) + "\n")
    mark = "correct" if target["correct"] else "incorrect"
    print(f"Resolved {target['id']} — {mark}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Gets It prediction logger")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--save", action="store_true", help="Save a new prediction")
    group.add_argument("--resolve", action="store_true", help="Resolve last unresolved prediction")

    # Save args
    parser.add_argument("--domain", help="Domain: work, personal, technical, creative")
    parser.add_argument("--predicted", help="Your predicted choice")
    parser.add_argument("--options", help='JSON array of options, e.g. \'["A","B"]\'')
    parser.add_argument("--context", help="Short description of the decision")
    parser.add_argument("--confidence", type=float, help="Confidence 0.0-1.0")
    parser.add_argument("--conversation-id", help="Session/conversation identifier")
    parser.add_argument("--turn-number", type=int, default=0, help="Message turn number")

    # Resolve args
    parser.add_argument("--actual", help="The user's actual choice")

    # Override data path
    parser.add_argument("--data-path", help="Override path to predictions JSONL")

    args = parser.parse_args()

    if args.data_path:
        global _data_path_override
        _data_path_override = Path(args.data_path)

    if args.save:
        for field in ["domain", "predicted", "options", "context", "confidence"]:
            if getattr(args, field) is None:
                print(f"Error: --{field} is required with --save")
                raise SystemExit(1)
        save_prediction(args)
    elif args.resolve:
        if args.actual is None:
            print("Error: --actual is required with --resolve")
            raise SystemExit(1)
        resolve_prediction(args)


if __name__ == "__main__":
    main()
