#!/usr/bin/env python3
"""Aggregate blind and deterministic scores into benchmark.json/.md."""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iteration", required=True)
    parser.add_argument("--baseline-label", default="baseline")
    parser.add_argument("--candidate-label", required=True)
    parser.add_argument("--evals", type=Path, default=ROOT / "evals" / "evals.json")
    return parser.parse_args()


def mean_std(values: list[float]) -> dict:
    if not values:
        return {"mean": None, "stddev": None, "min": None, "max": None}
    return {
        "mean": round(statistics.mean(values), 2),
        "stddev": round(statistics.pstdev(values), 2),
        "min": round(min(values), 2),
        "max": round(max(values), 2),
    }


def load_static(run_dir: Path) -> dict:
    path = run_dir / "static-grading.json"
    if not path.exists():
        raise FileNotFoundError(f"Run static_grade.py first: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    args = parse_args()
    eval_data = json.loads(args.evals.read_text(encoding="utf-8"))
    cases_by_id = {case["case_id"]: case for case in eval_data["evals"]}
    iteration_dir = ROOT / "benchmarks" / args.iteration
    runs = []
    for case_id, case in cases_by_id.items():
        compare_root = iteration_dir / case_id / "comparisons" / f"{args.baseline_label}-vs-{args.candidate_label}"
        for summary_path in sorted(compare_root.glob("run-*/comparison-summary.json")):
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
            run_number = summary["run_number"]
            for role, label in (("baseline", args.baseline_label), ("candidate", args.candidate_label)):
                run_dir = iteration_dir / case_id / label / f"run-{run_number}"
                static = load_static(run_dir)
                blind = summary["scores"][role]
                composite = round(0.8 * blind + 0.2 * static["static_score"], 2)
                runs.append({
                    "eval_id": case["id"],
                    "eval_name": case["name"],
                    "case_id": case_id,
                    "split": case["split"],
                    "configuration": role,
                    "label": label,
                    "run_number": run_number,
                    "result": {
                        "blind_score": blind,
                        "static_score": static["static_score"],
                        "composite_score": composite,
                        "critical_violations": static["critical_violations"],
                    },
                })

    summaries = {}
    for split in ("dev", "holdout", "all"):
        split_runs = runs if split == "all" else [run for run in runs if run["split"] == split]
        summaries[split] = {}
        for configuration in ("baseline", "candidate"):
            config_runs = [run for run in split_runs if run["configuration"] == configuration]
            summaries[split][configuration] = {
                metric: mean_std([run["result"][metric] for run in config_runs])
                for metric in ("blind_score", "static_score", "composite_score")
            }
            summaries[split][configuration]["critical_violations"] = sum(
                len(run["result"]["critical_violations"]) for run in config_runs
            )
        base = summaries[split]["baseline"]["composite_score"]["mean"]
        cand = summaries[split]["candidate"]["composite_score"]["mean"]
        summaries[split]["relative_improvement_percent"] = (
            round((cand - base) / base * 100, 2) if base not in (None, 0) and cand is not None else None
        )

    benchmark = {
        "metadata": {
            "skill_name": eval_data["skill_name"],
            "benchmark_version": eval_data["benchmark_version"],
            "iteration": args.iteration,
            "baseline_label": args.baseline_label,
            "candidate_label": args.candidate_label,
            "order_swapped_blind_judging": True,
            "composite_formula": "0.8 * blind_score + 0.2 * static_score",
        },
        "runs": runs,
        "run_summary": summaries,
        "acceptance": {
            "holdout_relative_improvement_target_percent": 10.0,
            "holdout_target_met": (summaries["holdout"]["relative_improvement_percent"] or -999) >= 10.0,
            "holdout_candidate_static_not_below_baseline": (
                summaries["holdout"]["candidate"]["static_score"]["mean"] is not None
                and summaries["holdout"]["candidate"]["static_score"]["mean"]
                >= summaries["holdout"]["baseline"]["static_score"]["mean"]
            ),
            "candidate_critical_violations": summaries["all"]["candidate"]["critical_violations"],
        },
    }
    json_path = iteration_dir / "benchmark.json"
    json_path.write_text(json.dumps(benchmark, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        f"# Benchmark {args.iteration}",
        "",
        f"- Baseline: `{args.baseline_label}`",
        f"- Candidate: `{args.candidate_label}`",
        "- Composite: `80% blind + 20% static`",
        "",
        "| Split | Config | Blind | Static | Composite | Critical |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for split in ("dev", "holdout", "all"):
        for configuration in ("baseline", "candidate"):
            data = summaries[split][configuration]
            lines.append(
                f"| {split} | {configuration} | {data['blind_score']['mean']} | "
                f"{data['static_score']['mean']} | {data['composite_score']['mean']} | "
                f"{data['critical_violations']} |"
            )
        lines.append(f"| {split} | relative improvement |  |  | **{summaries[split]['relative_improvement_percent']}%** |  |")
    lines.extend([
        "",
        "## Acceptance",
        "",
        f"- Holdout ≥10%: **{'PASS' if benchmark['acceptance']['holdout_target_met'] else 'FAIL'}**",
        f"- Holdout static not below baseline: **{'PASS' if benchmark['acceptance']['holdout_candidate_static_not_below_baseline'] else 'FAIL'}**",
        f"- Candidate critical violations: **{benchmark['acceptance']['candidate_critical_violations']}**",
        "",
    ])
    (iteration_dir / "benchmark.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(benchmark["run_summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
