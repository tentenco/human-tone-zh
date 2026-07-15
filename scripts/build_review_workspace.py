#!/usr/bin/env python3
"""Build a skill-creator-compatible review workspace from benchmark runs."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iteration", required=True)
    parser.add_argument("--baseline-label", default="baseline")
    parser.add_argument("--candidate-label", required=True)
    parser.add_argument("--split", choices=["dev", "holdout", "all"], default="dev")
    parser.add_argument("--evals", type=Path, default=ROOT / "evals" / "evals.json")
    return parser.parse_args()


def grading_payload(static: dict) -> dict:
    expectations = []
    for span, passed in static["protected_spans"].items():
        expectations.append({
            "text": f"保留 protected span：{span}",
            "passed": passed,
            "evidence": "在輸出中逐字找到" if passed else "輸出未逐字保留",
        })
    for phrase, passed in static["must_remove"].items():
        expectations.append({
            "text": f"移除指定殘留：{phrase}",
            "passed": passed,
            "evidence": "輸出已移除" if passed else "輸出仍殘留",
        })
    token_pass = not static["added_tokens"] and not static["missing_tokens"]
    expectations.append({
        "text": "數字、網址與識別碼沒有新增或遺失",
        "passed": token_pass,
        "evidence": f"missing={static['missing_tokens']}; added={static['added_tokens']}",
    })
    expectations.append({
        "text": "長度與改動 scope 合理",
        "passed": static["length_ok"],
        "evidence": f"length_ratio={static['length_ratio']}",
    })
    passed = sum(item["passed"] for item in expectations)
    return {
        "expectations": expectations,
        "summary": {
            "passed": passed,
            "failed": len(expectations) - passed,
            "total": len(expectations),
            "pass_rate": round(passed / max(1, len(expectations)), 4),
        },
    }


def main() -> int:
    args = parse_args()
    data = json.loads(args.evals.read_text(encoding="utf-8"))
    cases = data["evals"]
    if args.split != "all":
        cases = [case for case in cases if case["split"] == args.split]

    source_root = ROOT / "benchmarks" / args.iteration
    review_root = ROOT / "tenten-human-tone-tw-workspace" / args.iteration
    if review_root.exists():
        shutil.rmtree(review_root)
    review_root.mkdir(parents=True)

    viewer_runs = []
    for case in cases:
        case_review = review_root / case["case_id"]
        case_review.mkdir()
        metadata = {
            "eval_id": case["id"],
            "eval_name": case["name"],
            "prompt": f"{case['prompt']}\n\n原文：\n{case['input_text']}",
            "assertions": case["expectations"],
        }
        (case_review / "eval_metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        compare_path = source_root / case["case_id"] / "comparisons" / f"{args.baseline_label}-vs-{args.candidate_label}" / "run-1" / "comparison-summary.json"
        compare = json.loads(compare_path.read_text(encoding="utf-8")) if compare_path.exists() else None
        for role, label, viewer_config in (
            ("old_skill", args.baseline_label, "without_skill"),
            ("with_skill", args.candidate_label, "with_skill"),
        ):
            source_run = source_root / case["case_id"] / label / "run-1"
            if not (source_run / "result.json").exists():
                continue
            payload = json.loads((source_run / "result.json").read_text(encoding="utf-8"))
            static = json.loads((source_run / "static-grading.json").read_text(encoding="utf-8"))
            run_dir = case_review / role
            (run_dir / "outputs").mkdir(parents=True)
            (run_dir / "outputs" / "final.md").write_text(payload["final_text"] + "\n", encoding="utf-8")
            (run_dir / "grading.json").write_text(json.dumps(grading_payload(static), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            blind = compare["scores"]["baseline" if role == "old_skill" else "candidate"] if compare else 0
            composite = 0.8 * blind + 0.2 * static["static_score"]
            timing_path = source_run / "timing.json"
            timing = json.loads(timing_path.read_text(encoding="utf-8")) if timing_path.exists() else {}
            viewer_runs.append({
                "eval_id": case["id"],
                "eval_name": case["name"],
                "configuration": viewer_config,
                "run_number": 1,
                "result": {
                    "pass_rate": round(composite / 100, 4),
                    "passed": round(composite, 2),
                    "failed": round(100 - composite, 2),
                    "total": 100,
                    "time_seconds": timing.get("duration_seconds", 0),
                    "tokens": timing.get("usage", {}).get("total_tokens", 0),
                    "tool_calls": 0,
                    "errors": int(bool(static["critical_violations"])),
                },
                "expectations": grading_payload(static)["expectations"],
                "notes": [f"blind={blind}", f"static={static['static_score']}", f"label={label}"],
            })

    benchmark = {
        "metadata": {
            "skill_name": "tenten-human-tone-tw",
            "timestamp": args.iteration,
            "evals_run": [case["id"] for case in cases],
            "runs_per_configuration": 1,
        },
        "runs": viewer_runs,
        "run_summary": {},
        "notes": [
            "Viewer pass_rate displays the composite score divided by 100.",
            "without_skill is the speak-human-tw-master baseline; with_skill is the candidate.",
            "Blind scores are averaged across two judgments with A/B order swapped.",
        ],
    }
    viewer_benchmark = review_root / "viewer-benchmark.json"
    viewer_benchmark.write_text(json.dumps(benchmark, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(review_root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
