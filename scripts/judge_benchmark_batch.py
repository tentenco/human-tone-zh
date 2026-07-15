#!/usr/bin/env python3
"""Blind, order-swapped batch judge for paired benchmark outputs."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "evals" / "schemas" / "batch-judge-output.schema.json"
WEIGHTS = {
    "human_voice": 0.30,
    "specificity": 0.15,
    "rhythm": 0.15,
    "taiwan_usage": 0.15,
    "scene_fit": 0.10,
    "fidelity": 0.15,
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iteration", required=True)
    parser.add_argument("--baseline-label", default="baseline")
    parser.add_argument("--candidate-label", required=True)
    parser.add_argument("--split", choices=["dev", "holdout", "all"], default="holdout")
    parser.add_argument("--evals", type=Path, required=True)
    parser.add_argument("--model", default="opus")
    parser.add_argument("--effort", choices=["low", "medium", "high", "max"], default="high")
    parser.add_argument("--force", action="store_true")
    return parser.parse_args()


def weighted_score(side: dict) -> float:
    value = sum(side[key] * weight for key, weight in WEIGHTS.items()) * 10
    if side.get("critical_violations"):
        value = min(value, 55.0)
    return round(value, 2)


def read_final(path: Path) -> str:
    return json.loads(path.read_text(encoding="utf-8"))["final_text"]


def load_jobs(args: argparse.Namespace) -> list[dict]:
    cases = json.loads(args.evals.read_text(encoding="utf-8"))["evals"]
    if args.split != "all":
        cases = [case for case in cases if case["split"] == args.split]
    jobs = []
    for case in cases:
        case_dir = ROOT / "benchmarks" / args.iteration / case["case_id"]
        for candidate_path in sorted((case_dir / args.candidate_label).glob("run-*/result.json")):
            run = int(candidate_path.parent.name.split("-")[-1])
            baseline_path = case_dir / args.baseline_label / f"run-{run}" / "result.json"
            if not baseline_path.exists():
                raise FileNotFoundError(f"missing pair: {case['case_id']} run-{run}")
            jobs.append({
                "pair_id": f"{case['case_id']}::run-{run}",
                "case": case,
                "run": run,
                "baseline": read_final(baseline_path),
                "candidate": read_final(candidate_path),
            })
    return jobs


def make_prompt(jobs: list[dict], swapped: bool) -> str:
    rendered = []
    for job in jobs:
        case = job["case"]
        a = job["candidate"] if swapped else job["baseline"]
        b = job["baseline"] if swapped else job["candidate"]
        expectations = "\n".join(f"- {item}" for item in case["expectations"])
        protected = "\n".join(f"- {item}" for item in case.get("must_preserve", [])) or "- 無"
        rendered.append(f"""## {job['pair_id']}
場景：{case['scene']}
原始任務：{case['prompt']}
成功條件：
{expectations}
必須保留：
{protected}
原文：
<source>{case['input_text']}</source>
輸出 A：
<output-a>{a}</output-a>
輸出 B：
<output-b>{b}</output-b>""")
    pairs = "\n\n".join(rendered)
    return f"""你是繁體中文（臺灣）資深文字編輯，正在做盲化 A/B 批次評測。不要猜 A/B 來源，不偏好改得多。真人感不等於口語化；正式場景要像該領域真人編輯。

每一對各自以 1 到 10 的整數評分：human_voice 30%、specificity 15%、rhythm 15%、taiwan_usage 15%、scene_fit 10%、fidelity 15%。

critical_violations 只列：編造或遺失事實／數字／網址、明列 must-preserve 片段的實質漂移、作者立場改變、引文漂移或嚴重場景錯判。純標點、助詞或不影響意思的語序差異不要列 critical，但可在 fidelity 扣分。原文已自然時，原文放行可以勝過重寫。逐對獨立評，不讓上一題影響下一題。

cases 必須依下列 pair_id 順序完整回傳：
{pairs}
"""


def call_claude(args: argparse.Namespace, jobs: list[dict], swapped: bool) -> tuple[dict, dict]:
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    command = [
        "claude", "-p", "--safe-mode", "--disable-slash-commands", "--tools", "",
        "--no-session-persistence", "--model", args.model, "--effort", args.effort,
        "--output-format", "json", "--json-schema", schema,
    ]
    completed = subprocess.run(
        command,
        input=make_prompt(jobs, swapped),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=ROOT,
        env={**os.environ, "NO_COLOR": "1"},
    )
    if completed.returncode != 0:
        detail = completed.stderr.strip()
        try:
            detail = json.loads(completed.stdout).get("result", detail)
        except (json.JSONDecodeError, AttributeError):
            pass
        raise RuntimeError(f"claude exit={completed.returncode}: {detail}")
    envelope = json.loads(completed.stdout)
    payload = envelope.get("structured_output")
    if not isinstance(payload, dict):
        result = envelope.get("result")
        payload = json.loads(result) if isinstance(result, str) else result
    if not isinstance(payload, dict):
        raise ValueError("Claude output did not contain structured JSON")
    expected = [job["pair_id"] for job in jobs]
    actual = [case["pair_id"] for case in payload["cases"]]
    if actual != expected:
        raise ValueError("pair order or coverage mismatch")
    return payload, envelope


def main() -> int:
    args = parse_args()
    jobs = load_jobs(args)
    if not jobs:
        print("No paired jobs", file=sys.stderr)
        return 2
    batch_dir = ROOT / "benchmarks" / args.iteration / "batch-judgments"
    batch_dir.mkdir(parents=True, exist_ok=True)
    payloads = []
    for index, swapped in enumerate((False, True), start=1):
        path = batch_dir / f"pass-{index}.json"
        if path.exists() and not args.force:
            payload = json.loads(path.read_text(encoding="utf-8"))["judgment"]
        else:
            payload, envelope = call_claude(args, jobs, swapped)
            path.write_text(json.dumps({"swapped": swapped, "judgment": payload}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            (batch_dir / f"pass-{index}.raw.json").write_text(json.dumps(envelope, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        payloads.append(payload)
        print(f"pass-{index}: {len(payload['cases'])} pairs", flush=True)

    for offset, job in enumerate(jobs):
        normal = payloads[0]["cases"][offset]
        swapped = payloads[1]["cases"][offset]
        baseline_scores = [weighted_score(normal["A"]), weighted_score(swapped["B"])]
        candidate_scores = [weighted_score(normal["B"]), weighted_score(swapped["A"])]
        scores = {
            "baseline": round(sum(baseline_scores) / 2, 2),
            "candidate": round(sum(candidate_scores) / 2, 2),
        }
        summary = {
            "case_id": job["case"]["case_id"],
            "run_number": job["run"],
            "order_swapped": True,
            "scores": scores,
            "delta": round(scores["candidate"] - scores["baseline"], 2),
        }
        compare_dir = (
            ROOT / "benchmarks" / args.iteration / job["case"]["case_id"] / "comparisons"
            / f"{args.baseline_label}-vs-{args.candidate_label}" / f"run-{job['run']}"
        )
        compare_dir.mkdir(parents=True, exist_ok=True)
        (compare_dir / "comparison-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"completed {len(jobs)} paired comparisons")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
