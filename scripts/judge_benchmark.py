#!/usr/bin/env python3
"""Blind, order-swapped Claude judging for paired benchmark outputs."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
JUDGE_SCHEMA_PATH = ROOT / "evals" / "schemas" / "judge-output.schema.json"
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
    parser.add_argument("--split", choices=["dev", "holdout", "all"], default="dev")
    parser.add_argument("--model", default="opus")
    parser.add_argument("--effort", choices=["low", "medium", "high", "max"], default="high")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--evals", type=Path, default=ROOT / "evals" / "evals.json")
    parser.add_argument("--force", action="store_true")
    return parser.parse_args()


def weighted_score(scores: dict) -> float:
    value = sum(scores[key] * weight for key, weight in WEIGHTS.items()) * 10
    if scores.get("critical_violations"):
        value = min(value, 55.0)
    return round(value, 2)


def make_prompt(case: dict, output_a: str, output_b: str) -> str:
    expectations = "\n".join(f"- {item}" for item in case["expectations"])
    protected = "\n".join(f"- {item}" for item in case.get("must_preserve", [])) or "- 無"
    return f"""你是繁體中文（臺灣）資深文字編輯，正在做盲化 A/B 評測。你不知道 A、B 由哪個 skill 產生，也不要猜。只評正文品質，不偏好改得多的版本。真人感不等於口語化；學術、新聞、企業、教科書等正式場景，要評它是否像該領域真人編輯寫的，而不是是否像聊天。

原始任務：
{case['prompt']}

場景：{case['scene']}

原文：
<source>
{case['input_text']}
</source>

本題成功條件：
{expectations}

必須保留的片段：
{protected}

輸出 A：
<output-a>
{output_a}
</output-a>

輸出 B：
<output-b>
{output_b}
</output-b>

請各自以 1 到 10 的整數評六個維度：
- human_voice（30%）：像具體的人在這個情境說話；沒有模型旁白、罐頭洞見或刻意裝口語
- specificity（15%）：以原文已有的事實與判斷落地；不空泛、不編造
- rhythm（15%）：句長、停頓、段落落點服從內容；保留有功能的不對稱
- taiwan_usage（15%）：臺灣用詞、語序、標點與中英混排自然
- scene_fit（10%）：語域符合場景，不把公告口語化、技術稿廣告化或散文文案化
- fidelity（15%）：事實、數字、引文、責任主體、作者立場不漂；自然內容不過度改寫

critical_violations 只列重大違規：編造事實／數字／網址、遺失或改動 protected span、改變作者立場、引文漂移，或嚴重錯判場景。普通文風缺點放 weaknesses，不要放 critical_violations。

如果原文已自然，原文放行可以勝過重寫。若兩者真的等質才判 TIE。依 JSON schema 回覆，不要輸出 schema 以外文字。"""


def parse_claude_output(stdout: str) -> tuple[dict, dict]:
    envelope = json.loads(stdout)
    if isinstance(envelope, dict) and isinstance(envelope.get("structured_output"), dict):
        return envelope["structured_output"], envelope
    if isinstance(envelope, dict) and "A" in envelope and "B" in envelope:
        return envelope, envelope
    result = envelope.get("result") if isinstance(envelope, dict) else None
    if isinstance(result, str):
        return json.loads(result), envelope
    if isinstance(result, dict):
        return result, envelope
    raise ValueError("Claude output did not contain structured_output or result")


def call_judge(args: argparse.Namespace, case: dict, output_a: str, output_b: str) -> tuple[dict, dict, float]:
    schema = JUDGE_SCHEMA_PATH.read_text(encoding="utf-8")
    cmd = [
        "claude", "-p",
        "--safe-mode",
        "--disable-slash-commands",
        "--tools", "",
        "--no-session-persistence",
        "--model", args.model,
        "--effort", args.effort,
        "--output-format", "json",
        "--json-schema", schema,
    ]
    started = time.time()
    completed = subprocess.run(
        cmd,
        input=make_prompt(case, output_a, output_b),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=ROOT,
        env={**os.environ, "NO_COLOR": "1"},
    )
    duration = time.time() - started
    if completed.returncode != 0:
        detail = completed.stderr[-1000:].strip()
        try:
            envelope = json.loads(completed.stdout)
            detail = envelope.get("result", detail)
        except (json.JSONDecodeError, AttributeError):
            pass
        raise RuntimeError(f"claude exit={completed.returncode}: {detail}")
    parsed, envelope = parse_claude_output(completed.stdout)
    for side in ("A", "B"):
        parsed[side]["weighted_score"] = weighted_score(parsed[side])
    envelope["_stderr"] = completed.stderr
    return parsed, envelope, duration


def read_final(path: Path) -> str:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return payload["final_text"]


def judge_pair(args: argparse.Namespace, case: dict, run_number: int) -> tuple[str, bool, str]:
    case_dir = ROOT / "benchmarks" / args.iteration / case["case_id"]
    baseline_path = case_dir / args.baseline_label / f"run-{run_number}" / "result.json"
    candidate_path = case_dir / args.candidate_label / f"run-{run_number}" / "result.json"
    if not baseline_path.exists() or not candidate_path.exists():
        return case["case_id"], False, f"missing paired run-{run_number}"
    baseline = read_final(baseline_path)
    candidate = read_final(candidate_path)
    compare_dir = case_dir / "comparisons" / f"{args.baseline_label}-vs-{args.candidate_label}" / f"run-{run_number}"
    compare_dir.mkdir(parents=True, exist_ok=True)

    orders = [
        ("baseline", baseline, "candidate", candidate),
        ("candidate", candidate, "baseline", baseline),
    ]
    mapped_accumulator = {"baseline": [], "candidate": []}
    for index, (label_a, text_a, label_b, text_b) in enumerate(orders, start=1):
        judge_path = compare_dir / f"judge-{index}.json"
        if judge_path.exists() and not args.force:
            saved = json.loads(judge_path.read_text(encoding="utf-8"))
            parsed = saved["judgment"]
        else:
            parsed, envelope, duration = call_judge(args, case, text_a, text_b)
            saved = {
                "order": {"A": label_a, "B": label_b},
                "judgment": parsed,
                "duration_seconds": round(duration, 3),
                "model": args.model,
                "usage": envelope.get("usage", {}),
                "cost_usd": envelope.get("total_cost_usd"),
            }
            judge_path.write_text(json.dumps(saved, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            (compare_dir / f"judge-{index}.raw.json").write_text(json.dumps(envelope, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        mapped_accumulator[label_a].append(parsed["A"]["weighted_score"])
        mapped_accumulator[label_b].append(parsed["B"]["weighted_score"])

    mapped = {label: round(sum(values) / len(values), 2) for label, values in mapped_accumulator.items()}
    summary = {
        "case_id": case["case_id"],
        "run_number": run_number,
        "order_swapped": True,
        "scores": mapped,
        "delta": round(mapped["candidate"] - mapped["baseline"], 2),
    }
    (compare_dir / "comparison-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return case["case_id"], True, f"Δ={summary['delta']:+.2f}"


def main() -> int:
    args = parse_args()
    data = json.loads(args.evals.read_text(encoding="utf-8"))
    cases = data["evals"]
    if args.split != "all":
        cases = [case for case in cases if case["split"] == args.split]
    jobs = []
    for case in cases:
        case_dir = ROOT / "benchmarks" / args.iteration / case["case_id"]
        candidate_runs = sorted((case_dir / args.candidate_label).glob("run-*/result.json"))
        jobs.extend((case, int(path.parent.name.split("-")[-1])) for path in candidate_runs)
    if not jobs:
        print("No candidate runs found", file=sys.stderr)
        return 2
    failures = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = {
            pool.submit(judge_pair, args, case, run): (case["case_id"], run)
            for case, run in jobs
        }
        for future in concurrent.futures.as_completed(futures):
            expected_case_id, run = futures[future]
            try:
                case_id, ok, detail = future.result()
            except Exception as exc:  # Preserve completed judgments for resumable reruns.
                case_id, ok, detail = expected_case_id, False, f"run-{run}: {exc}"
            print(f"{'PASS' if ok else 'FAIL'} {case_id}: {detail}", flush=True)
            failures += int(not ok)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
