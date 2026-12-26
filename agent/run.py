"""run.py --label L --model provider/id --out results.jsonl [--tasks a,b] [--reps N] [--thinking high]
Runs omp (or pi, with --harness pi) headless on a fresh git checkout per run, then grades it with hidden tests."""
import argparse, glob, json, os, pathlib, re, shutil, statistics as st, subprocess, sys, threading, time
from grade import grade
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; HOME = pathlib.Path.home()
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from privacy import sanitize_text
TASKS = ["a_bugfix", "b_feature", "c_tests", "d_refactor", "e_longctx", "f_hard"]
ap = argparse.ArgumentParser()
for a in ("label", "model", "out"): ap.add_argument("--" + a, required=True)
ap.add_argument("--tasks", default=",".join(TASKS)); ap.add_argument("--reps", type=int, help="default: the standard 22 runs, 5 of b_feature and f_hard and 3 of the rest"); ap.add_argument("--first", type=int, default=1)
ap.add_argument("--thinking", default="high"); ap.add_argument("--max-time", type=int, default=1200)
ap.add_argument("--config", default=str(HERE / "overlay.yml"))
ap.add_argument("--harness", choices=("omp", "pi"), default="omp", help="pi has no --config or --max-time: set the temperature on the server")
ap.add_argument("--retry-api", action="store_true", help="Retry transient remote API errors with exponential backoff")
A = ap.parse_args()
A.config = str(pathlib.Path(A.config).resolve())


def vram():
    return int(subprocess.check_output(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"], text=True).split()[0])


def session(d):
    r = dict(turns=0, tool_calls=0, tool_errors=0, input=0, output=0, cache_read=0, reasoning=0, cost=0.0, ttft_ms=[], decode_tps=[], prefill_tps=[], max_prompt=0, stop=[], peeked_stdlib=False)
    for f in glob.glob(str(d / "**/*.jsonl"), recursive=True):
        for line in open(f):
            try: m = json.loads(line).get("message") or {}
            except (ValueError, AttributeError): continue
            if m.get("role") == "toolResult" and m.get("isError"): r["tool_errors"] += 1
            if m.get("role") != "assistant": continue
            u = m.get("usage", {}); r["turns"] += 1
            for c in m.get("content", []):
                if c.get("type") == "toolCall":
                    r["tool_calls"] += 1
                    if re.search(r"/usr/lib/python3|import asyncio|asyncio\.__file__", json.dumps(c.get("arguments", {}))): r["peeked_stdlib"] = True
            for k, s in (("input", "input"), ("output", "output"), ("cache_read", "cacheRead"), ("reasoning", "reasoningTokens")): r[k] += u.get(s) or 0
            r["cost"] += (u.get("cost") or {}).get("total") or 0
            r["max_prompt"] = max(r["max_prompt"], (u.get("input") or 0) + (u.get("cacheRead") or 0))
            if m.get("stopReason") not in ("stop", "toolUse"): r["stop"].append([m.get("stopReason"), sanitize_text(str(m.get("errorMessage"))[:300])])
            t, d_ = m.get("ttft"), m.get("duration")
            if t:
                r["ttft_ms"].append(round(t))
                if d_ and d_ - t > 200 and (u.get("output") or 0) >= 32: r["decode_tps"].append(round(u["output"] / (d_ - t) * 1000, 1))
                if (u.get("input") or 0) >= 4000: r["prefill_tps"].append(round(u["input"] / t * 1000))
    return r


REPS = {t: A.reps or (5 if t in ("b_feature", "f_hard") else 3) for t in A.tasks.split(",")}
for rep in range(A.first, A.first + max(REPS.values())):
    for task in [t for t in REPS if rep < A.first + REPS[t]]:
        base = HOME / "devbench-runs" / A.label / f"{task}-{rep}"; shutil.rmtree(base, ignore_errors=True); work = base / "repo"
        shutil.copytree(HERE / "tasks" / task / "repo", work, ignore=shutil.ignore_patterns("__pycache__")); (work / ".gitignore").write_text("__pycache__/\n")
        for c in (["init", "-q", "-b", "main"], ["add", "-A"], ["-c", "user.name=bench", "-c", "user.email=bench@localhost", "commit", "-qm", "base"]): subprocess.run(["git", *c], cwd=work, check=True)
        for attempt in range(1, 6):
          if attempt > 1: shutil.rmtree(base, ignore_errors=True); shutil.copytree(HERE / "tasks" / task / "repo", work, ignore=shutil.ignore_patterns("__pycache__")); (work / ".gitignore").write_text("__pycache__/\n"); [subprocess.run(["git", *c], cwd=work, check=True) for c in (["init", "-q", "-b", "main"], ["add", "-A"], ["-c", "user.name=bench", "-c", "user.email=bench@localhost", "commit", "-qm", "base"])]
          low, stop = [vram()], threading.Event()
          def watch():
              while not stop.wait(2): low[0] = min(low[0], vram())
          th = threading.Thread(target=watch, daemon=True); th.start(); t0 = time.time()
          cmd = [os.environ.get("OMP", "omp"), "-p", "--no-title", "--no-skills", "--no-extensions", "--model", A.model, "--thinking", A.thinking,
                 "--config", A.config, "--session-dir", str(base / "session"), "--max-time", str(A.max_time)]
          if A.harness == "pi":   # PI may hold a command with arguments, for example "bun /path/to/cli.js"
              cmd = [*os.environ.get("PI", "pi").split(), "-p", "--offline", "--no-extensions", "--no-skills", "--no-prompt-templates", "--no-context-files", "--no-mcp", "--no-approve",
                     "--model", A.model, "--thinking", A.thinking, "--session-dir", str(base / "session")]
          with open(HERE / "tasks" / task / "PROMPT.md") as i, open(base / "out.txt", "w") as o, open(base / "err.txt", "w") as e:
              try: rc = subprocess.run(cmd, cwd=work, stdin=i, stdout=o, stderr=e, timeout=A.max_time + 60).returncode
              except subprocess.TimeoutExpired: rc = "timeout"
          wall = round(time.time() - t0, 1); stop.set(); th.join()
          s = session(base / "session"); g = grade(task, work)
          diff = subprocess.run("git add -AN; git diff --stat | tail -1", shell=True, cwd=work, capture_output=True, text=True).stdout.strip()
          row = dict(label=A.label, harness=A.harness, model=A.model, thinking=A.thinking, task=task, rep=rep, passed=g["passed"], score=g["score"], detail=sanitize_text(g["detail"]), rc=rc, wall_s=wall, vram_free_min_mib=low[0], diff=diff, time=int(t0), **s)
          api_err = isinstance(rc, str) or (rc != 0 and not s["turns"]) or (not g["passed"] and any(x[0] == "error" and "loop" not in x[1].lower() for x in s["stop"]))
          if not (api_err and A.retry_api) or attempt == 5: break
          print(f"retry {task}-{rep} attempt {attempt}: rc={rc} stop={s['stop'][:1]}", flush=True); time.sleep(15 * 2 ** (attempt - 1))
        row["attempts"] = attempt
        with open(A.out, "a") as f: f.write(json.dumps(row) + "\n")
        med = lambda x: round(st.median(x), 1) if x else None
        print(f"{A.label} {task}-{rep} {'PASS' if g['passed'] else 'FAIL'} score={g['score']} wall={wall}s turns={s['turns']} in={s['input']} cached={s['cache_read']} out={s['output']} dec={med(s['decode_tps'])} ttft={med(s['ttft_ms'])} vram={low[0]} rc={rc} stop={s['stop'][:1]} peek={s['peeked_stdlib']}", flush=True)
