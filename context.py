"""context.py URL MODEL LABEL [--sizes 100000,240000,480000]      URL ends in /v1
Speed and recall with the context really filled, in one growing conversation, as an agent does it. For each size:
read that many tokens cold, find 20 facts spread through them (each sits among thousands
of lookalike sentences) and 20 distinct ones (each names its own city), then answer 16 different requests at T=1, one turn
after another. At the end the last message is changed once ("branch"): some engines then read part of it, or all of it, again."""
import argparse, json, pathlib, re, statistics as st, subprocess, threading, time, urllib.request, uuid
from privacy import sanitize_text

ap = argparse.ArgumentParser(); [ap.add_argument(a) for a in ("url", "model", "label")]
ap.add_argument("--sizes", default="100000,240000,480000"); A = ap.parse_args()
HERE = pathlib.Path(__file__).parent; OUT = HERE / "results" / A.label; OUT.mkdir(parents=True, exist_ok=True)
ASKS = json.loads((HERE / "prompts.json").read_text(encoding="utf-8")); rows, gpu, done = [], [], threading.Event()


def poll():
    while not done.is_set():
        try: gpu.append([float(x) for x in subprocess.check_output(["nvidia-smi", "--query-gpu=memory.free,temperature.gpu,power.draw", "--format=csv,noheader,nounits"], text=True).splitlines()[0].split(",")])
        except Exception: pass
        time.sleep(1)


def chat(messages, max_tokens, temp, seed):
    if isinstance(messages, str): messages = [{"role": "user", "content": messages}]
    body = dict(model=A.model, messages=messages, max_tokens=max_tokens, temperature=temp, top_p=.95, top_k=64, min_p=0, seed=seed,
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
    if "completion_tokens" not in usage or "prompt_tokens" not in usage:
        raise RuntimeError("server omitted token usage in streaming response")
    n = usage["completion_tokens"]
    return dict(prompt=usage["prompt_tokens"], out=n, ttft=round(first - t0, 3), secs=round(last - first, 4),
                tps=round((n - 1) / (last - first), 1) if n > 20 else None, reasoning_chars=thought, answer="".join(parts))


def section(i): return f"Section {i}. The team measured pump {i % 17} at {i * 37 % 911} units, compared it with pump {i % 13} and wrote down that valve {i * 7 % 101} needed attention before day {i % 29 + 1}."
CITIES = "Lisbon Oslo Nairobi Quito Hanoi Dublin Cairo Lima Tallinn Osaka Prague Dakar Toronto Muscat Bergen Havana Riga Perth Seville Tunis".split()
def code(t): m = re.search(r"```[^\n]*\n(.*?)\n?```", t, re.S); return "\n".join(x.rstrip() for x in (m.group(1) if m else t).strip().splitlines())
def noted(i, total):   # the text, with 20 distinct facts at even distances
    k = next((k for k in range(20) if i == int(total * (.03 + .05 * k))), None)
    return section(i) if k is None else section(i) + f"\n\nThe storage room in {CITIES[k]} opens with code {7919 * (k + 3) % 9000 + 1000}."
def rec(**k):
    rows.append(k)
    (OUT / "context.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


threading.Thread(target=poll, daemon=True).start()
for p in ASKS: chat(p["text"], 200, 1.0, 99)                                   # warm-up, not recorded
few, many = (chat("\n\n".join(map(section, range(1000, 1000 + n))), 8, 0, 1)["prompt"] for n in (100, 1100))
per = (many - few) / 1000   # tokens per section on this server, without the fixed cost of its chat template
for size in map(int, A.sizes.split(",")):
    total = int(size / per); notes = uuid.uuid4().hex + "\n" + "\n\n".join(noted(i, total) for i in range(1, total))   # unique first line: nothing is cached
    talk = []
    def turn(text, max_tokens, temp, seed):
        talk.append({"role": "user", "content": text}); m = chat(talk, max_tokens, temp, seed)
        talk.append({"role": "assistant", "content": m["answer"]}); return m
    try:
        for n, depth in enumerate([.5] + [round(.02 + .05 * k, 2) for k in range(20) if k != 10]):
            i = int(total * depth); m = turn((notes + "\n\n" if n == 0 else "") + f"How many units did the team measure in Section {i}? Answer with the number only.", 20, 0, 1)
            rec(kind="recall", size=size, depth=depth, cold=n == 0, correct=re.findall(r"\d+", m["answer"])[-1:] == [str(i * 37 % 911)], **m)
        for k in sorted(range(20), key=lambda k: k * 7 % 20):   # mixed order, so the answers don't follow the text
            m = turn(f"What code opens the storage room in {CITIES[k]}? Answer with the number only.", 20, 0, 1)
            rec(kind="fact", size=size, depth=round(.03 + .05 * k, 2), correct=re.findall(r"\d+", m["answer"])[-1:] == [str(7919 * (k + 3) % 9000 + 1000)], **m)
        for p in ASKS:
            m = turn("Ignore the notes for this one.\n\n" + p["text"], p.get("max", 700), 1.0, 1)
            rec(kind="write", size=size, name=p["name"], group=p["kind"], correct=code(m["answer"]) == code(p["expect"]) if "expect" in p else None, **m)
        m = chat(talk[:-2] + [{"role": "user", "content": "In one line: what is a mutex?"}], 60, 0, 1); rec(kind="branch", size=size, **m)
    except Exception as e:   # the usual one: the engine kept a smaller window than it was asked for
        body = e.read().decode("utf-8", "replace")[:500] if hasattr(e, "read") else ""
        rec(kind="failed", size=size, error=sanitize_text(repr(e)), body=sanitize_text(body)); print(size, "FAILED", rows[-1]); continue
    mine = [r for r in rows if r["size"] == size]; cold = mine[0]; w = [r for r in mine if r["kind"] == "write"]
    print(f"{size}: prompt {cold['prompt']}, cold read {cold['prompt'] / cold['ttft']:.0f} tok/s ({cold['ttft']:.0f} s), recall {sum(r['correct'] for r in mine if r['kind'] == 'recall')}/{sum(r['kind'] == 'recall' for r in mine)}, distinct facts {sum(r['correct'] for r in mine if r['kind'] == 'fact')}/20, next turn starts in {st.median(r['ttft'] for r in w):.2f} s, after changing the last message in {mine[-1]['ttft']:.1f} s")
    print("   writing", f"{st.mean([r['tps'] for r in w if r['tps']] or [0]):.0f} tok/s:", ", ".join(f"{r['name']} {r['tps']}" for r in w))
    print("   exact edits", [r["correct"] for r in w if r["correct"] is not None])
done.set()
if gpu:
    g = list(zip(*gpu)); rec(kind="gpu", size=0, free_min_mib=min(g[0]), temp_max=max(g[1]), power_mean=round(st.mean(g[2]))); print(rows[-1])
else:
    print("warning: nvidia-smi produced no GPU telemetry samples")
