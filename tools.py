"""tools.py URL MODEL LABEL [REPS]      URL ends in /v1
Does the engine really support tool calling? Each case checks the parsed call, not the text. T=1, streaming and non-streaming."""
import json, pathlib, sys, urllib.request

URL, MODEL, LABEL = sys.argv[1:4]
REPS = int(sys.argv[4]) if len(sys.argv) > 4 else 5
fn = lambda name, desc, props, req: {"type": "function", "function": {"name": name, "description": desc, "parameters": {"type": "object", "properties": props, "required": req}}}
S, I = {"type": "string"}, {"type": "integer"}
TOOLS = [
    fn("read_file", "Read a text file.", {"path": S, "start_line": I, "end_line": I}, ["path"]),
    fn("write_file", "Write a file with exactly this content.", {"path": S, "content": S}, ["path", "content"]),
    fn("run_tests", "Run test files.", {"files": {"type": "array", "items": S}, "options": {"type": "object", "properties": {"verbose": {"type": "boolean"}, "timeout": I}}}, ["files"]),
]
CODE = 'def f(a, b):\n    """x < y && "z" </b>"""\n    return {"k": [a, b], "s": \'it\\\'s\'}\n'


def ask(messages, seed, stream):
    body = dict(model=MODEL, messages=messages, tools=TOOLS, temperature=1.0, top_p=.95, top_k=64, min_p=0, seed=seed,
                max_tokens=4096, stream=stream, reasoning_effort="low")
    req = urllib.request.Request(URL.rstrip("/") + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        if not stream:
            c = json.load(r)["choices"][0]
            return c["message"], c["finish_reason"]
        msg, calls, end = {"role": "assistant", "content": ""}, {}, None
        for line in r:
            if not line.startswith(b"data: ") or b"[DONE]" in line: continue
            d = json.loads(line[6:])
            if not d.get("choices"): continue
            c = d["choices"][0]; end = c.get("finish_reason") or end; delta = c.get("delta") or {}
            msg["content"] += delta.get("content") or ""
            for t in delta.get("tool_calls") or []:
                k = calls.setdefault(t.get("index", 0), {"id": "", "type": "function", "function": {"name": "", "arguments": ""}})
                k["id"] = t.get("id") or k["id"]; f = t.get("function") or {}
                k["function"]["name"] += f.get("name") or ""; k["function"]["arguments"] += f.get("arguments") or ""
        if calls: msg["tool_calls"] = [calls[i] for i in sorted(calls)]
        return msg, end


def calls(m): return [(c["function"]["name"], json.loads(c["function"]["arguments"])) for c in m.get("tool_calls") or []]
def user(t): return [{"role": "system", "content": "You are a coding agent. Use the tools when they are needed."}, {"role": "user", "content": t}]


def simple(seed, st):
    m, end = ask(user("Read lines 10 to 25 of src/app.py."), seed, st)
    return calls(m) == [("read_file", {"path": "src/app.py", "start_line": 10, "end_line": 25})] and end == "tool_calls", m

def nested(seed, st):
    m, _ = ask(user("Run tests/test_a.py and tests/test_b.py together in one call, verbose, with a timeout of 90."), seed, st)
    return calls(m) == [("run_tests", {"files": ["tests/test_a.py", "tests/test_b.py"], "options": {"verbose": True, "timeout": 90}})], m

def exact(seed, st):
    m, _ = ask(user("Write exactly this to f.py, with a newline at the end:\n```python\n" + CODE + "```"), seed, st)
    c = calls(m)
    return len(c) == 1 and c[0][0] == "write_file" and c[0][1].get("path") == "f.py" and c[0][1].get("content", "").strip("\n") == CODE.strip("\n"), m

def none(seed, st):
    m, end = ask(user("Without using any tool: what is 17 + 25?"), seed, st)
    return not m.get("tool_calls") and "42" in (m.get("content") or "") and end == "stop", m

def chain(seed, st):
    """call -> result -> second call that depends on it -> result -> final answer"""
    h = user("Read config.json, then read the file its \"entry\" field names, and tell me the value of LIMIT in that file.")
    for want, result in (("config.json", '{"entry": "lib/core_7.py"}'), ("lib/core_7.py", "LIMIT = 8431\n")):
        m, _ = ask(h, seed, st); c = calls(m)
        if len(c) != 1 or c[0][0] != "read_file" or c[0][1].get("path") != want: return False, m
        h += [m, {"role": "tool", "tool_call_id": m["tool_calls"][0]["id"], "content": result}]
    m, _ = ask(h, seed, st)
    return not m.get("tool_calls") and "8431" in (m.get("content") or "").replace(",", ""), m


if __name__ == "__main__":
    out = pathlib.Path(__file__).parent / "results" / LABEL; out.mkdir(parents=True, exist_ok=True); rows = []
    for case in (simple, nested, exact, none, chain):
        for st in (False, True):
            for seed in range(1, REPS + 1):
                try: ok, m = case(seed, st)
                except Exception as e: ok, m = False, {"error": repr(e)}
                rows.append(dict(label=LABEL, case=case.__name__, stream=st, seed=seed, ok=ok, message=m))
            r = rows[-REPS:]; print(f"{LABEL} {case.__name__:7} stream={st!s:5} {sum(x['ok'] for x in r)}/{REPS}", flush=True)
    (out / "tools.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    print(f"{LABEL} total {sum(r['ok'] for r in rows)}/{len(rows)}")
