#!/usr/bin/env python3
"""Run isolated Codex rewrite trials against one local skill."""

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
DEFAULT_EVALS = ROOT / "evals" / "evals.json"
OUTPUT_SCHEMA = ROOT / "evals" / "schemas" / "rewrite-output.schema.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skill-path", required=True, type=Path)
    parser.add_argument("--label", required=True)
    parser.add_argument("--iteration", required=True)
    parser.add_argument("--split", choices=["dev", "holdout", "all"], default="dev")
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--model", default="gpt-5.6-sol")
    parser.add_argument("--reasoning", choices=["low", "medium", "high", "xhigh"], default="medium")
    parser.add_argument("--evals", type=Path, default=DEFAULT_EVALS)
    parser.add_argument("--force", action="store_true")
    return parser.parse_args()


def load_cases(path: Path, split: str) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    cases = data["evals"]
    if split != "all":
        cases = [case for case in cases if case["split"] == split]
    return cases


def make_prompt(case: dict) -> str:
    return f"""你正在執行隔離的寫作評測。

先完整讀取目前工作目錄的 ./SKILL.md，再按它的導航讀取這一題需要的 ./references/ 檔案。不得讀取 evals、benchmarks、ref、全域 skills 或工作目錄外的檔案。

這是單次、非互動執行；使用者已明確授權直接交付，不要停在確認清單。只把可直接使用的正文放進 final_text，不要把變更摘要、自評、分析過程或 Markdown code fence 混進正文。若原文已自然，action 用 preserve 並原文放行。不要查網路，不要新增原文沒有的事實。

case_id: {case['case_id']}
場景: {case['scene']}
使用者要求:
{case['prompt']}

原文:
<source>
{case['input_text']}
</source>

依指定 JSON schema 回覆。case_id 必須原樣回傳。"""


def extract_usage(events_path: Path) -> dict:
    usage: dict = {}
    if not events_path.exists():
        return usage
    for line in events_path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        for key in ("usage", "token_usage", "metrics"):
            if isinstance(event.get(key), dict):
                usage.update(event[key])
        if event.get("type") in {"turn.completed", "response.completed"}:
            payload = event.get("turn") or event.get("response") or {}
            if isinstance(payload, dict):
                for key in ("usage", "token_usage"):
                    if isinstance(payload.get(key), dict):
                        usage.update(payload[key])
    return usage


def run_one(args: argparse.Namespace, case: dict, run_number: int) -> tuple[str, bool, str]:
    out_dir = ROOT / "benchmarks" / args.iteration / case["case_id"] / args.label / f"run-{run_number}"
    out_dir.mkdir(parents=True, exist_ok=True)
    result_path = out_dir / "result.json"
    if result_path.exists() and not args.force:
        return case["case_id"], True, "cached"

    transcript_path = out_dir / "transcript.jsonl"
    stderr_path = out_dir / "stderr.log"
    cmd = [
        "codex", "exec",
        "--ephemeral",
        "--ignore-user-config",
        "--ignore-rules",
        "--skip-git-repo-check",
        "--sandbox", "read-only",
        "-C", str(args.skill_path.resolve()),
        "--model", args.model,
        "--config", f'model_reasoning_effort="{args.reasoning}"',
        "--output-schema", str(OUTPUT_SCHEMA),
        "--output-last-message", str(result_path),
        "--json",
        "-",
    ]
    started = time.time()
    completed = subprocess.run(
        cmd,
        input=make_prompt(case),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env={**os.environ, "NO_COLOR": "1"},
    )
    duration = time.time() - started
    transcript_path.write_text(completed.stdout, encoding="utf-8")
    stderr_path.write_text(completed.stderr, encoding="utf-8")
    timing = {
        "duration_seconds": round(duration, 3),
        "exit_code": completed.returncode,
        "model": args.model,
        "reasoning": args.reasoning,
        "usage": extract_usage(transcript_path),
    }
    (out_dir / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if completed.returncode != 0 or not result_path.exists():
        return case["case_id"], False, f"exit={completed.returncode}"
    try:
        payload = json.loads(result_path.read_text(encoding="utf-8"))
        if payload.get("case_id") != case["case_id"]:
            raise ValueError("case_id mismatch")
    except (json.JSONDecodeError, ValueError) as exc:
        return case["case_id"], False, str(exc)
    return case["case_id"], True, f"{duration:.1f}s"


def main() -> int:
    args = parse_args()
    args.skill_path = args.skill_path.resolve()
    if not (args.skill_path / "SKILL.md").exists():
        print(f"Missing SKILL.md: {args.skill_path}", file=sys.stderr)
        return 2
    cases = load_cases(args.evals, args.split)
    jobs = [(case, run) for case in cases for run in range(1, args.repetitions + 1)]
    failures = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = [pool.submit(run_one, args, case, run) for case, run in jobs]
        for future in concurrent.futures.as_completed(futures):
            case_id, ok, detail = future.result()
            print(f"{'PASS' if ok else 'FAIL'} {case_id}: {detail}", flush=True)
            failures += int(not ok)
    print(f"Completed {len(jobs) - failures}/{len(jobs)} runs", flush=True)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
