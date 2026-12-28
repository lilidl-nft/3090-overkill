"""report.py [--check]    Reads results/*/ and rewrites the table in README.md. --check only validates files and privacy."""
import json, pathlib, statistics as st, subprocess, sys
from privacy import scan_paths, tracked_files

ROOT = pathlib.Path(__file__).parent; TASKS = ["a_bugfix", "b_feature", "c_tests", "d_refactor", "e_longctx", "f_hard"]
WINDOW, MIN_FREE, TARGET_SIZES, MIN_FULL_PROMPT = 524288, 700, (100000, 240000, 480000), 460000
POWER = 300    # watts; see "Why 300 W" in METHOD.md
TIE = 3 / 22   # setups this close in runs passed are tied, and time decides
CASES = ("simple", "nested", "exact", "none", "chain")
KEYS = set(json.loads((ROOT / "results/_template/setup.json").read_text(encoding="utf-8")))


def rows(d, name):
    f = d / name
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()] if f.exists() else []


def is_tracked_dir(d):
    try:
        rel = str(d.resolve().relative_to(ROOT.resolve())).replace("\\", "/")
        out = subprocess.check_output(["git", "-C", str(ROOT), "ls-files", rel], text=True, stderr=subprocess.DEVNULL)
        return bool(out.strip())
    except Exception:
        return True


def read(d):
    s = json.loads((d / "setup.json").read_text(encoding="utf-8")); bad = sorted(KEYS - set(s))
    ctx, tools, agent = rows(d, "context.jsonl"), rows(d, "tools.jsonl"), rows(d, "agent.jsonl")
    free = [r["free_min_mib"] for r in ctx if r.get("kind") == "gpu" and r.get("free_min_mib") is not None] + [
        r["vram_free_min_mib"] for r in agent if r.get("vram_free_min_mib") is not None
    ] + ([s["least_free_mib"]] if "least_free_mib" in s else [])   # optional: a lower value seen outside these two files
    gates = {"window": s["window"] >= WINDOW if "window" in s else None, "headroom": min(free) >= MIN_FREE if free else None}
    if tools:
        score = {(c, m): sum(bool(r.get("ok")) for r in tools if r.get("case") == c and r.get("stream") == m) for c in CASES for m in (False, True)}
        gates["tools"] = min(score.values()) >= 4
    else: gates["tools"] = None
    ctx_runs = [r for r in ctx if r.get("size")]
    failed_sizes = {r["size"] for r in ctx_runs if r.get("kind") == "failed"}
    recall_sizes = sorted({r["size"] for r in ctx_runs if r.get("kind") == "recall"})
    full = max(recall_sizes, default=0)
    found = {z: [bool(r.get("correct")) for r in ctx_runs if r["size"] == z and r.get("kind") == "fact"] for z in TARGET_SIZES}   # lookalike facts ("recall") are only informative
    facts = {z: sum(v) / len(v) for z, v in found.items() if v}
    asked = [bool(r.get("tps")) for r in ctx_runs if r["size"] == TARGET_SIZES[-1] and r.get("kind") == "write"]   # no speed: the answer was too short to measure
    cold_rows = [r for r in ctx_runs if r["size"] == full and r.get("cold") and r.get("kind") == "recall"]
    actual_full_prompt = max((r.get("prompt") or 0 for r in cold_rows), default=0)
    if ctx_runs:
        reached = not failed_sizes and actual_full_prompt >= MIN_FULL_PROMPT
        if not reached or any(v < .8 for v in facts.values()): gates["full context"] = False
        else: gates["full context"] = True if len(facts) == len(TARGET_SIZES) else None
        gates["writing at 480K"] = sum(asked) / len(asked) >= .8 if asked else None
    else:
        gates["full context"] = gates["writing at 480K"] = None
    cold = [r["prompt"] / r["ttft"] for r in cold_rows if r.get("prompt") and r.get("ttft")]
    write = [r["tps"] for r in ctx_runs if r["size"] == full and r.get("kind") == "write" and r.get("tps")]
    done = all(sum(r.get("task") == t for r in agent) >= 3 for t in TASKS)
    gates["agent run"] = True if done else None
    return dict(name=d.name, s=s, bad=bad, gates=gates, free=min(free) if free else None, full=full, cold=cold, write=write, wrote=any(r["size"] == full and r.get("kind") == "write" for r in ctx_runs), agent=agent, done=done,
                passed=st.mean(r["passed"] for r in agent) if done else -1,
                minutes=sum(st.mean(r["wall_s"] for r in agent if r["task"] == t) for t in TASKS) / 60 if done else 1e9)


def verdict(g):
    failed = [k for k, v in g.items() if v is False]; missing = [k for k, v in g.items() if v is None]
    return "out: " + ", ".join(failed) if failed else "pending: " + ", ".join(missing) if missing else "qualifies"


def ranked(all_):
    """Qualified setups first. The one with most runs passed and all those within TIE of it go by time; then the same with the rest."""
    out = []
    for ok in (True, False):
        left = [r for r in all_ if (verdict(r["gates"]) == "qualifies") == ok]
        while left:
            best = max(r["passed"] for r in left)
            tied = [r for r in left if best - r["passed"] <= TIE + 1e-9]
            out += sorted(tied, key=lambda r: r["minutes"]); left = [r for r in left if r not in tied]
    return out


def table(all_):
    """Times only compare at the same power limit, so setups measured at another one get their own table."""
    same = [r for r in all_ if r["s"].get("power_limit_w") == POWER]; other = [r for r in all_ if r not in same]
    parts = [f"**At {POWER} W, the limit in the method:**\n\n" + one_table(same)] if same else []
    if other: parts.append("**At another power limit.** Don't compare these times with the table above:\n\n" + one_table(other, True))
    return "\n\n".join(parts)


def one_table(all_, power=False):
    out = ["| Setup | OS | Window | Least free VRAM | Agent tasks passed | Time per task set | Reading, context full | Writing, context full | Status |", "|---|---|---:|---:|---:|---:|---:|---:|---|"]
    if power: out[0] = out[0].replace("| OS |", "| OS, power limit |")
    for r in ranked(all_):
        s = r["s"]; at = f" at {r['full'] // 1000}K"
        out.append(f"| [{s['engine']}](results/{r['name']})<br>{s['model']} | {s['os']}{", " + str(s["power_limit_w"]) + " W" if power else ""} | {s['window'] // 1024}K | "
                   + (f"{r['free']:.0f} MiB" if r["free"] is not None else "pending") + " | "
                   + (f"{sum(x['passed'] for x in r['agent'])} of {len(r['agent'])} ({sum(x['passed'] for x in r['agent']) / len(r['agent']):.0%}) | {r['minutes']:.1f} min" if r["done"] else "pending | pending") + " | "
                   + (f"{r['cold'][0]:,.0f} tok/s{at}" if r["cold"] else "pending") + " | "
                   + (f"{st.mean(r['write']):,.0f} tok/s{at}" if r["write"] else f"failed{at}" if r["wrote"] else "pending") + f" | {verdict(r['gates'])} |")
    return "\n".join(out)


if __name__ == "__main__":
    all_, missing_setup = [], []
    for d in sorted((ROOT / "results").iterdir()):
        if not d.is_dir() or d.name.startswith("_"):
            continue
        if not (d / "setup.json").exists():
            if is_tracked_dir(d):
                missing_setup.append(d.name)
            else:
                print(f"{d.name} skipped (untracked folder without setup.json yet)")
            continue
        all_.append(read(d))
    for name in missing_setup:
        print(f"{name} MISSING setup.json")
    for r in all_:
        print(r["name"], "MISSING FIELDS " + ", ".join(r["bad"]) if r["bad"] else verdict(r["gates"]))
    privacy_findings = scan_paths(tracked_files(ROOT), ROOT)
    if privacy_findings:
        print(f"PRIVACY CHECK FAILED ({len(privacy_findings)} finding(s)):")
        for item in privacy_findings:
            print(f"  {item['path']}:{item['line']} [{item['category']}] {item['preview']}")
    if missing_setup or any(r["bad"] for r in all_) or privacy_findings:
        sys.exit(1)
    if "--check" not in sys.argv:
        f = ROOT / "README.md"; t = f.read_text(encoding="utf-8"); a, b = "<!-- results -->\n", "\n<!-- /results -->"
        f.write_text(t[:t.index(a) + len(a)] + table(all_) + t[t.index(b):], encoding="utf-8", newline="\n")
