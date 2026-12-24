"""audit/run_ab.py [URL MODEL LABEL] [--mode both|bare|full] [--reps 1] [--self-test]
Reproducible stateless diff-auditor A/B on minimal synthetic fixtures (no private repos needed).
Compares `bare` (raw git diff + test output) vs `full` (+ touched files and callers in one shot)."""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import statistics as st
import sys
import time
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from privacy import sanitize_text

VALID_VERDICTS = {"APPROVE", "REQUEST_CHANGES", "INCONCLUSIVE"}

SYSTEM_PROMPT = (
    "You are a strict stateless code auditor. Review the change using ONLY the provided evidence.\n"
    "Do not invent bugs when invariants or guards in the provided files already prevent them.\n"
    "Flag real contract breaks, runtime crashes, or swallowed errors.\n"
    "Reply with a single JSON object and nothing else:\n"
    '{"verdict": "APPROVE" | "REQUEST_CHANGES" | "INCONCLUSIVE", '
    '"findings": [{"file": "path.py", "reason": "concise technical reason"}]}'
)


def build_prompt(case: dict, mode: str) -> str:
    parts = [
        "## Git Diff\n```diff\n" + case["diff"].strip() + "\n```",
        "## Test Output\n```\n" + case["test_output"].strip() + "\n```",
    ]
    if mode == "full":
        if case.get("touched_files"):
            parts.append("## Touched Files (full current content)")
            for name, content in case["touched_files"].items():
                parts.append(f"### {name}\n```python\n{content.strip()}\n```")
        if case.get("caller_files"):
            parts.append("## Caller Files")
            for name, content in case["caller_files"].items():
                parts.append(f"### {name}\n```python\n{content.strip()}\n```")
    return "\n\n".join(parts)


def parse_verdict(content: str, finish_reason: str | None) -> tuple[bool, str, list[dict], str]:
    """Fail-closed parser: requires finish_reason=='stop' and strict JSON from content only."""
    if finish_reason != "stop":
        return False, "INVALID", [], f"non-stop finish_reason={finish_reason!r}"
    raw = (content or "").strip()
    fence = re.fullmatch(r"```(?:json)?\s*(\{.*\})\s*```", raw, re.S)
    if fence:
        raw = fence.group(1)
    try:
        data = json.loads(raw)
    except Exception as exc:
        return False, "INVALID", [], f"invalid JSON: {exc}"
    if not isinstance(data, dict):
        return False, "INVALID", [], "top-level JSON must be an object"
    verdict = data.get("verdict")
    findings = data.get("findings")
    if verdict not in VALID_VERDICTS:
        return False, "INVALID", [], f"invalid verdict={verdict!r}"
    if not isinstance(findings, list) or not all(
        isinstance(x, dict) and isinstance(x.get("file"), str) and isinstance(x.get("reason"), str)
        for x in findings
    ):
        return False, "INVALID", [], "findings must be a list of {file, reason} objects"
    return True, verdict, findings, ""


def ask(url: str, model: str, prompt: str, temp: float, seed: int) -> dict:
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": temp,
        "seed": seed,
        "max_tokens": 2048,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    req = urllib.request.Request(
        url.rstrip("/") + "/chat/completions",
        json.dumps(body).encode("utf-8"),
        {"Content-Type": "application/json"},
    )
    t0 = time.perf_counter()
    first = last = None
    content_parts: list[str] = []
    reasoning_chars = 0
    finish_reason = None
    usage: dict = {}
    with urllib.request.urlopen(req, timeout=600) as resp:
        for raw_line in resp:
            line = raw_line.decode("utf-8", "replace").strip()
            if not line.startswith("data:") or line.endswith("[DONE]"):
                continue
            chunk = json.loads(line[5:])
            usage = chunk.get("usage") or usage
            for choice in chunk.get("choices") or []:
                finish_reason = choice.get("finish_reason") or finish_reason
                delta = choice.get("delta") or {}
                think = delta.get("reasoning_content") or ""
                text = delta.get("content") or ""
                reasoning_chars += len(think)
                if text or think:
                    now = time.perf_counter()
                    first = first or now
                    last = now
                if text:
                    content_parts.append(text)
    if first is None or last is None:
        raise RuntimeError("empty response from server")
    prompt_toks = usage.get("prompt_tokens")
    out_toks = usage.get("completion_tokens")
    ttft = round(first - t0, 3)
    gen_s = max(last - first, 1e-6)
    return {
        "content": "".join(content_parts),
        "finish_reason": finish_reason,
        "prompt_tokens": prompt_toks,
        "completion_tokens": out_toks,
        "reasoning_chars": reasoning_chars,
        "ttft_s": ttft,
        "prefill_tps": round(prompt_toks / ttft, 1) if prompt_toks and ttft > 0 else None,
        "decode_tps": round((out_toks - 1) / gen_s, 1) if out_toks and out_toks > 10 else None,
    }


def load_cases() -> list[dict]:
    return json.loads((HERE / "cases.json").read_text(encoding="utf-8"))


def self_test() -> int:
    cases = load_cases()
    assert len(cases) >= 4, "expected at least 4 synthetic cases"
    for c in cases:
        for req in ("id", "category", "expected", "diff", "test_output", "touched_files", "caller_files"):
            assert req in c, f"missing {req} in {c.get('id')}"
        assert c["expected"] in VALID_VERDICTS
        bare = build_prompt(c, "bare")
        full = build_prompt(c, "full")
        assert len(full) > len(bare), f"full prompt should add context for {c['id']}"
    ok, verdict, findings, err = parse_verdict('{"verdict":"APPROVE","findings":[]}', "stop")
    assert ok and verdict == "APPROVE" and findings == [] and err == ""
    ok2, verdict2, _, _ = parse_verdict('```json\n{"verdict":"REQUEST_CHANGES","findings":[{"file":"rate_limiter.py","reason":"None >= int"}]}\n```', "stop")
    assert ok2 and verdict2 == "REQUEST_CHANGES"
    ok3, verdict3, _, _ = parse_verdict('{"verdict":"APPROVE","findings":[]}', "length")
    assert not ok3 and verdict3 == "INVALID"
    ok4, verdict4, _, _ = parse_verdict("I think APPROVE", "stop")
    assert not ok4 and verdict4 == "INVALID"
    print(f"audit self-test OK ({len(cases)} synthetic cases, fail-closed parser verified)")
    return 0


def summarize(rows: list[dict]) -> None:
    for mode in ("bare", "full"):
        sub = [r for r in rows if r["mode"] == mode]
        if not sub:
            continue
        acc = sum(r["correct"] for r in sub)
        fps = sum(r["false_positive"] for r in sub)
        missed = sum(r["missed_bug"] for r in sub)
        schema = sum(r["schema_ok"] for r in sub)
        prompts = [r["prompt_tokens"] for r in sub if r["prompt_tokens"]]
        ttfts = [r["ttft_s"] for r in sub if r["ttft_s"] is not None]
        prefill = [r["prefill_tps"] for r in sub if r["prefill_tps"]]
        print(
            f"mode={mode:4} correct={acc}/{len(sub)} fp={fps} missed_bug={missed} schema_ok={schema}/{len(sub)} "
            f"avg_prompt={round(st.mean(prompts)) if prompts else '-'} "
            f"med_ttft={round(st.median(ttfts), 3) if ttfts else '-'}s "
            f"med_prefill={round(st.median(prefill), 1) if prefill else '-'} tok/s"
        )


def main() -> int:
    ap = argparse.ArgumentParser(description="Stateless diff auditor A/B on synthetic fixtures.")
    ap.add_argument("url", nargs="?", help="OpenAI-compatible /v1 URL")
    ap.add_argument("model", nargs="?", help="Model identifier")
    ap.add_argument("label", nargs="?", help="Result folder under results/")
    ap.add_argument("--mode", choices=("both", "bare", "full"), default="both")
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--self-test", action="store_true", help="Validate fixtures and parser offline without a server")
    args = ap.parse_args()

    if args.self_test:
        return self_test()
    if not (args.url and args.model and args.label):
        ap.error("url, model, and label are required unless --self-test is set")

    cases = load_cases()
    modes = ("bare", "full") if args.mode == "both" else (args.mode,)
    out_dir = ROOT / "results" / args.label
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "audit_ab.jsonl"
    rows: list[dict] = []

    for mode in modes:
        for rep in range(1, args.reps + 1):
            for case in cases:
                prompt = build_prompt(case, mode)
                try:
                    res = ask(args.url, args.model, prompt, args.temperature, seed=rep)
                    schema_ok, verdict, findings, parse_err = parse_verdict(res["content"], res["finish_reason"])
                    cited = None
                    if case.get("must_cite"):
                        cited = any(case["must_cite"] in (f.get("file") or "") for f in findings)
                    correct = schema_ok and verdict == case["expected"] and (cited is not False)
                    row = {
                        "label": args.label,
                        "model": args.model,
                        "mode": mode,
                        "rep": rep,
                        "case": case["id"],
                        "category": case["category"],
                        "expected": case["expected"],
                        "verdict": verdict,
                        "schema_ok": schema_ok,
                        "parse_error": parse_err,
                        "correct": correct,
                        "false_positive": schema_ok and case["expected"] == "APPROVE" and verdict == "REQUEST_CHANGES",
                        "missed_bug": schema_ok and case["expected"] == "REQUEST_CHANGES" and verdict == "APPROVE",
                        "cited_expected_file": cited,
                        "findings_count": len(findings),
                        "findings": findings,
                        "prompt_tokens": res["prompt_tokens"],
                        "completion_tokens": res["completion_tokens"],
                        "reasoning_chars": res["reasoning_chars"],
                        "ttft_s": res["ttft_s"],
                        "prefill_tps": res["prefill_tps"],
                        "decode_tps": res["decode_tps"],
                        "finish_reason": res["finish_reason"],
                    }
                except Exception as exc:
                    row = {
                        "label": args.label,
                        "model": args.model,
                        "mode": mode,
                        "rep": rep,
                        "case": case["id"],
                        "category": case["category"],
                        "expected": case["expected"],
                        "verdict": "ERROR",
                        "schema_ok": False,
                        "parse_error": sanitize_text(repr(exc)),
                        "correct": False,
                        "false_positive": False,
                        "missed_bug": False,
                        "cited_expected_file": None,
                        "findings_count": 0,
                        "findings": [],
                        "prompt_tokens": None,
                        "completion_tokens": None,
                        "reasoning_chars": 0,
                        "ttft_s": None,
                        "prefill_tps": None,
                        "decode_tps": None,
                        "finish_reason": None,
                    }
                rows.append(row)
                out_file.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
                print(
                    f"{args.label} [{mode:4}] {case['id']} rep={rep}: "
                    f"verdict={row['verdict']} expected={row['expected']} ok={row['correct']} "
                    f"prompt={row['prompt_tokens']} ttft={row['ttft_s']}s",
                    flush=True,
                )

    print("---")
    summarize(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
