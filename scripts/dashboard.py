#!/usr/bin/env python3
"""Dashboard for the Gets It metric.

Usage:
  python dashboard.py
  python dashboard.py --json   # machine-readable output
"""

import argparse
import json
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

CONFIG_PATH = Path.home() / ".getsit" / "config.json"
DEFAULT_DATA_PATH = Path.home() / ".getsit" / "predictions.jsonl"


def get_data_path() -> Path:
    if CONFIG_PATH.exists():
        config = json.loads(CONFIG_PATH.read_text())
        if "data_path" in config:
            return Path(config["data_path"])
    return DEFAULT_DATA_PATH


def load_predictions() -> list[dict]:
    data_path = get_data_path()
    if not data_path.exists():
        return []
    lines = data_path.read_text().strip().splitlines()
    if not lines or lines == [""]:
        return []
    return [json.loads(line) for line in lines]


def compute_scores(preds: list[dict]) -> dict:
    resolved = [p for p in preds if p.get("actual") is not None]
    if not resolved:
        return {"total": 0, "correct": 0, "accuracy": 0.0, "by_domain": {}, "recent": [], "trend": {}}

    total = len(resolved)
    correct = sum(1 for p in resolved if p["correct"])

    # By domain
    by_domain = {}
    domain_groups = defaultdict(list)
    for p in resolved:
        domain_groups[p["domain"]].append(p)
    for domain, group in sorted(domain_groups.items()):
        d_correct = sum(1 for p in group if p["correct"])
        by_domain[domain] = {
            "total": len(group),
            "correct": d_correct,
            "accuracy": d_correct / len(group),
        }

    # 7-day trend
    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(days=7)
    recent_preds = [p for p in resolved if datetime.fromisoformat(p["timestamp"]) > week_ago]
    if recent_preds:
        r_correct = sum(1 for p in recent_preds if p["correct"])
        trend = {"total": len(recent_preds), "correct": r_correct, "accuracy": r_correct / len(recent_preds)}
    else:
        trend = {"total": 0, "correct": 0, "accuracy": 0.0}

    # Last 5
    recent = resolved[-5:]

    return {
        "total": total,
        "correct": correct,
        "accuracy": correct / total,
        "by_domain": by_domain,
        "recent": recent,
        "trend": trend,
    }


def render(scores: dict) -> str:
    if scores["total"] == 0:
        return "No resolved predictions yet. Use Claude Code normally — the skill tracks decisions silently."

    lines = []
    lines.append("=" * 52)
    lines.append("  Gets It Dashboard")
    lines.append("=" * 52)
    lines.append("")

    pct = scores["accuracy"] * 100
    lines.append(f"  Overall:  {pct:5.1f}%  ({scores['correct']}/{scores['total']})")

    if scores["trend"]["total"] > 0:
        t = scores["trend"]
        tpct = t["accuracy"] * 100
        lines.append(f"  Last 7d:  {tpct:5.1f}%  ({t['correct']}/{t['total']})")

    lines.append("")
    lines.append("  By Domain:")
    lines.append("  " + "-" * 44)

    for domain, ds in sorted(scores["by_domain"].items()):
        pct = ds["accuracy"] * 100
        bar_len = int(ds["accuracy"] * 20)
        bar = "#" * bar_len + "." * (20 - bar_len)
        lines.append(f"  {domain:<12} [{bar}] {pct:5.1f}%  ({ds['correct']}/{ds['total']})")

    lines.append("")
    lines.append("  Recent:")
    lines.append("  " + "-" * 44)

    for p in reversed(scores["recent"]):
        mark = "+" if p["correct"] else "-"
        ctx = p.get("context_summary", "")[:40]
        lines.append(f"  [{mark}] {p['domain']:<12} {ctx}")

    lines.append("")
    lines.append("=" * 52)
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Gets It dashboard")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    args = parser.parse_args()

    preds = load_predictions()
    scores = compute_scores(preds)

    if args.json:
        # Remove non-serializable recent predictions detail for clean JSON
        output = {k: v for k, v in scores.items() if k != "recent"}
        output["recent_count"] = len(scores["recent"])
        print(json.dumps(output, indent=2))
    else:
        print(render(scores))


if __name__ == "__main__":
    main()
