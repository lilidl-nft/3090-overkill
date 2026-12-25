"""diag-long-context.py URL MODEL SIZE TAG OUT REPO
Every request is a NEW conversation: [notes + request], no earlier turns. Same notes in every configuration.
The first request (a write) reads everything cold. On this engine the later ones did too: the prefix was not reused."""
import json, pathlib, re, subprocess, sys, threading, time, urllib.request
URL, MODEL, SIZE, TAG, OUT, REPO = sys.argv[1:7]; SIZE = int(SIZE)
low = [10**9]; done = threading.Event()
def poll():
    while not done.is_set():
        try: low[0] = min(low[0], int(subprocess.check_output(["nvidia-smi","--query-gpu=memory.free","--format=csv,noheader,nounits"],text=True).split()[0]))
        except Exception: pass
        time.sleep(1)
threading.Thread(target=poll, daemon=True).start()
CITIES = "Lisbon Oslo Nairobi Quito Hanoi Dublin Cairo Lima Tallinn Osaka Prague Dakar Toronto Muscat Bergen Havana Riga Perth Seville Tunis".split()
def section(i): return f"Section {i}. The team measured pump {i % 17} at {i * 37 % 911} units, compared it with pump {i % 13} and wrote down that valve {i * 7 % 101} needed attention before day {i % 29 + 1}."
total = int(SIZE / 36.0)
def noted(i):
    k = next((k for k in range(20) if i == int(total * (.03 + .05 * k))), None)
    return section(i) if k is None else section(i) + f"\n\nThe storage room in {CITIES[k]} opens with code {7919 * (k + 3) % 9000 + 1000}."
notes = "diagnostico-fitq-0001\n" + "\n\n".join(noted(i) for i in range(1, total))
def chat(q, max_tokens, temp):
    b = dict(model=MODEL, messages=[{"role":"user","content":notes+"\n\n"+q}], max_tokens=max_tokens, temperature=temp, top_p=.95, top_k=64, min_p=0, seed=1,
             stream=True, stream_options={"include_usage":True}, reasoning_effort="none", chat_template_kwargs={"enable_thinking":False})
    r = urllib.request.Request(URL+"/chat/completions", json.dumps(b).encode(), {"Content-Type":"application/json"})
    first = last = None; u = {}; parts = []; end = None; t0 = time.perf_counter()
    with urllib.request.urlopen(r, timeout=1800) as h:
        for l in h:
            l = l.decode("utf-8","replace").strip()
            if not l.startswith("data:") or l.endswith("[DONE]"): continue
            j = json.loads(l[5:]); u = j.get("usage") or u
            for c in j.get("choices") or []:
                end = c.get("finish_reason") or end; x = (c.get("delta") or {}).get("content")
                if x: last = time.perf_counter(); first = first or last; parts.append(x)
    n = u.get("completion_tokens", 0)
    return dict(prompt=u.get("prompt_tokens"), cached=(u.get("prompt_tokens_details") or {}).get("cached_tokens"), out=n, finish=end,
                ttft=round(first-t0,3) if first else None, tps=round((n-1)/(last-first),1) if first and n > 20 else None, answer="".join(parts))
def save(**k):
    with open(OUT,"a",encoding="utf-8") as f: f.write(json.dumps(dict(tag=TAG,size=SIZE,**k),ensure_ascii=False)+"\n")
    print(TAG,SIZE,k.get("kind"),k.get("name",k.get("depth","")),k.get("prompt"),k.get("cached"),"out",k.get("out"),k.get("finish"),k.get("tps"),k.get("correct",""),repr((k.get("answer") or "")[:90]),flush=True)
try:
    for p in json.loads((pathlib.Path(REPO)/"prompts.json").read_text(encoding="utf-8")):
        save(kind="write",name=p["name"],**chat("Ignore the notes for this one.\n\n"+p["text"],p.get("max",700),1.0))
    for d in (.02,.17,.32,.47,.62,.77,.92):
        i = int(total*d); m = chat(f"How many units did the team measure in Section {i}? Answer with the number only.",20,0)
        save(kind="recall",depth=d,want=i*37%911,correct=str(i*37%911) in [n for n in re.findall(r"\d+",m["answer"]) if n != str(i)],**m)
except Exception as e: save(kind="failed",error=repr(e)[:300])
done.set(); save(kind="gpu",free_min_mib=low[0]); print("fin",TAG,SIZE,"VRAM min",low[0])
