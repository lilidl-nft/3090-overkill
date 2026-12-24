"""context.py URL MODEL LABEL [--sizes 100000,240000,480000]      URL ends in /v1
Speed and recall with the context really filled. For each size: read that many tokens cold, find five facts
spread through them, then write five answers x 3 seeds at T=1 on top of the cached text."""
import argparse, json, pathlib, re, statistics as st, subprocess, threading, time, urllib.request, uuid

ap = argparse.ArgumentParser(); [ap.add_argument(a) for a in ("url", "model", "label")]
ap.add_argument("--sizes", default="100000,240000,480000"); A = ap.parse_args()
HERE = pathlib.Path(__file__).parent; OUT = HERE / "results" / A.label; OUT.mkdir(parents=True, exist_ok=True)
ASKS = json.loads((HERE / "prompts.json").read_text(encoding="utf-8")); rows, gpu, done = [], [], threading.Event()


def poll():
    while not done.is_set():
        try: gpu.append([float(x) for x in subprocess.check_output(["nvidia-smi", "--query-gpu=memory.free,temperature.gpu,power.draw", "--format=csv,noheader,nounits"], text=True).splitlines()[0].split(",")])
        except Exception: pass
        time.sleep(1)


def chat(text, max_tokens, temp, seed):
    body = dict(model=A.model, messages=[{"role": "user", "content": text}], max_tokens=max_tokens, temperature=temp, top_p=.95, top_k=64, min_p=0, seed=seed,
                stream=True, stream_options={"include_usage": True}, reasoning_effort="none", chat_template_kwargs={"enable_thinking": False})
    req = urllib.request.Request(A.url.rstrip("/") + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    first = last = None; usage, parts, thought, t0 = {}, [], 0, time.perf_counter()
    with urllib.request.urlopen(req, timeout=1800) as r:
        for line in r:
            line = line.decode("utf-8", "replace").strip()
            if not line.startswith("data:") or line.endswith("[DONE]"): continue
            j = json.loads(line[5:]); usage = j.get("usage") or usage
            for c in j.get("choices") or []:
                d = c.get("delta") or {}; think = d.get("reasoning_content") or ""; thought += len(think)
                if d.get("content") or think: last = time.perf_counter(); first = first or last
                parts.append(d.get("content") or "")
    if first is None: raise RuntimeError("empty answer")
    n = usage["completion_tokens"]
    return dict(prompt=usage["prompt_tokens"], out=n, ttft=round(first - t0, 3), secs=round(last - first, 4),
                tps=round((n - 1) / (last - first), 1) if n > 20 else None, reasoning_chars=thought, answer="".join(parts))


def section(i): return f"Section {i}. The team measured pump {i % 17} at {i * 37 % 911} units, compared it with pump {i % 13} and wrote down that valve {i * 7 % 101} needed attention before day {i % 29 + 1}."
def code(t): m = re.search(r"```[^\n]*\n(.*?)\n?```", t, re.S); return "\n".join(x.rstrip() for x in (m.group(1) if m else t).strip().splitlines())
def rec(**k):
    rows.append(k)
    (OUT / "context.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


threading.Thread(target=poll, daemon=True).start()
for p in ASKS: chat(p["text"], 200, 1.0, 99)                                   # warm-up, not recorded
per = chat("\n\n".join(map(section, range(1000, 1100))), 8, 0, 1)["prompt"] / 100   # tokens per section on this server
for size in map(int, A.sizes.split(",")):
    total = int(size / per); notes = uuid.uuid4().hex + "\n" + "\n\n".join(map(section, range(1, total)))   # unique first line: nothing is cached
    try:
        for n, depth in enumerate((.5, .02, .25, .75, .98)):
            i = int(total * depth); m = chat(f"{notes}\n\nHow many units did the team measure in Section {i}? Answer with the number only.", 20, 0, 1)
            rec(kind="recall", size=size, depth=depth, cold=n == 0, correct=re.findall(r"\d+", m["answer"])[-1:] == [str(i * 37 % 911)], **m)
        for seed in (1, 2, 3):
            for p in ASKS:
                m = chat(notes + "\n\nIgnore the notes above.\n\n" + p["text"], p.get("max", 700), 1.0, seed)
                rec(kind="write", size=size, name=p["name"], seed=seed, correct=code(m["answer"]) == code(p["expect"]) if "expect" in p else None, **m)
    except Exception as e:   # the usual one: the engine kept a smaller window than it was asked for
        rec(kind="failed", size=size, error=repr(e), body=e.read().decode("utf-8", "replace")[:500] if hasattr(e, "read") else ""); print(size, "FAILED", rows[-1]); continue
    mine = [r for r in rows if r["size"] == size]; cold = mine[0]; w = [r for r in mine if r["kind"] == "write"]
    print(f"{size}: prompt {cold['prompt']}, cold read {cold['prompt'] / cold['ttft']:.0f} tok/s ({cold['ttft']:.0f} s), recall {sum(r['correct'] for r in mine if r['kind'] == 'recall')}/5, warm first token {st.median(r['ttft'] for r in w):.2f} s")
    for name in dict.fromkeys(r["name"] for r in w):
        print(f"   {name:9}", *[r["tps"] for r in w if r["name"] == name], "tok/s")
done.set(); g = list(zip(*gpu)); rec(kind="gpu", size=0, free_min_mib=min(g[0]), temp_max=max(g[1]), power_mean=round(st.mean(g[2]))); print(rows[-1])
