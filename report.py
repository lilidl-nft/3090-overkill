"""report.py [--check]    Reads results/*/ and rewrites the table in README.md. --check only validates the files."""
import json, pathlib, statistics as st, sys

ROOT = pathlib.Path(__file__).parent; TASKS = ["a_bugfix", "b_feature", "c_tests", "d_refactor", "e_longctx", "f_hard"]
WINDOW, MIN_FREE, CASES = 524288, 700, ("simple", "nested", "exact", "none", "chain")
KEYS = set(json.loads((ROOT / "results/_template/setup.json").read_text(encoding="utf-8")))


def rows(d, name):
    f = d / name
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []


def read(d):
    s = json.loads((d / "setup.json").read_text(encoding="utf-8")); bad = sorted(KEYS - set(s))
    ctx, tools, agent = rows(d, "context.jsonl"), rows(d, "tools.jsonl"), rows(d, "agent.jsonl")
    free = [r["free_min_mib"] for r in ctx if r["kind"] == "gpu"] + [r["vram_free_min_mib"] for r in agent]
    gates = {"window": s["window"] >= WINDOW if "window" in s else None, "headroom": min(free) >= MIN_FREE if free else None}
    if tools:
        score = {(c, m): sum(r["ok"] for r in tools if r["case"] == c and r["stream"] == m) for c in CASES for m in (False, True)}
        gates["tools"] = min(score.values()) >= 4
    else: gates["tools"] = None
    sizes = sorted({r["size"] for r in ctx if r["size"]}); full = max(sizes, default=0)
    recall = {z: sum(bool(r.get("correct")) for r in ctx if r["size"] == z and r["kind"] == "recall") for z in sizes}
    gates["full context"] = (full >= 480000 and min(recall.values()) >= 4) if sizes else None
    cold = [r["prompt"] / r["ttft"] for r in ctx if r["size"] == full and r.get("cold")]
    write = [r["tps"] for r in ctx if r["size"] == full and r["kind"] == "write" and r["tps"]]
    done = all(sum(r["task"] == t for r in agent) >= 3 for t in TASKS)
    gates["agent run"] = True if done else None
    return dict(name=d.name, s=s, bad=bad, gates=gates, free=min(free) if free else None, full=full, cold=cold, write=write, agent=agent, done=done,
                passed=st.mean(st.mean(r["passed"] for r in agent if r["task"] == t) for t in TASKS) if done else -1,
                minutes=sum(st.mean(r["wall_s"] for r in agent if r["task"] == t) for t in TASKS) / 60 if done else 1e9)


def verdict(g):
    failed = [k for k, v in g.items() if v is False]; missing = [k for k, v in g.items() if v is None]
    return "out: " + ", ".join(failed) if failed else "pending: " + ", ".join(missing) if missing else "qualifies"


def table(all_):
    out = ["| Setup | OS | Window | Least free VRAM | Agent tasks passed | Time per task set | Reading, context full | Writing, context full | Status |", "|---|---|---:|---:|---:|---:|---:|---:|---|"]
    for r in sorted(all_, key=lambda r: (verdict(r["gates"]) != "qualifies", -r["passed"], r["minutes"])):
        s = r["s"]; at = f" at {r['full'] // 1000}K"
        out.append(f"| [{s['engine']}](results/{r['name']})<br>{s['model']} | {s['os']} | {s['window'] // 1024}K | " + (f"{r['free']:.0f} MiB" if r["free"] else "pending") + " | "
                   + (f"{sum(x['passed'] for x in r['agent'])} of {len(r['agent'])} | {r['minutes']:.1f} min" if r["done"] else "pending | pending") + " | "
                   + (f"{r['cold'][0]:,.0f} tok/s{at}" if r["cold"] else "pending") + " | " + (f"{st.mean(r['write']):,.0f} tok/s{at}" if r["write"] else "pending") + f" | {verdict(r['gates'])} |")
    return "\n".join(out)


if __name__ == "__main__":
    all_ = [read(d) for d in sorted((ROOT / "results").iterdir()) if d.is_dir() and not d.name.startswith("_")]
    for r in all_: print(r["name"], "MISSING FIELDS " + ", ".join(r["bad"]) if r["bad"] else verdict(r["gates"]))
    if any(r["bad"] for r in all_): sys.exit(1)
    if "--check" not in sys.argv:
        f = ROOT / "README.md"; t = f.read_text(encoding="utf-8"); a, b = "<!-- results -->\n", "\n<!-- /results -->"
        f.write_text(t[:t.index(a) + len(a)] + table(all_) + t[t.index(b):], encoding="utf-8", newline="\n")
