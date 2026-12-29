"""charts.py    Draws charts/*.svg from the raw data in results/, one light and one dark version of each. Standard library only."""
import pathlib, statistics as st
from report import ROOT, TARGET_SIZES, TASKS, read, rows

OUT = ROOT / "charts"
TURBO, SNEO, FITQ = "glimmer-turbo-win-512k-win11", "sneo-512k-win11", "ampere-xceed-dense-fitq-512k-win11"   # measured at 420 W
TURBO3, SNEO3, FORGE, FORGE_UD = "glimmer-turbo-win-512k-win11-300w", "sneo-512k-win11-300w", "glimmer-forge-512k-win11", "glimmer-forge-ud-q4kxl-512k-win11"
TUNDRA, MAGNITUDE = "tundra-512k-win11-300w", "magnitude-qwen38-flash-next-256k-win11-300w"   # measured at 300 W, each against TURBO3
TURBO81 = "glimmer-turbo-win-v0.8.1-512k-win11-300w"
NAMES = {TURBO: "glimmer-turbo-win v0.6.0", SNEO: "Sneo 56e399c", FITQ: "AmpereXceed v0.8.2, FITQ", TURBO3: "glimmer-turbo-win v0.6.0", SNEO3: "Sneo 56e399c", FORGE: "Forge v0.2.3", FORGE_UD: "Forge v0.2.3, UD-Q4_K_XL",
         TUNDRA: "Tundra v0.1.0", MAGNITUDE: "Magnitude 0.3.55", TURBO81: "glimmer-turbo-win v0.8.1", "512K": "512K window", "1M": "1M window", "omp": "omp 19.8.11", "pi": "Pi 1.5.2"}   # with the version tested, because charts travel without the text
THEMES = {
    "light": dict(bg="#ffffff", ink="#191919", soft="#666666", grid="#e4e4e4", colors={TURBO: "#257de0", SNEO: "#f47230", FITQ: "#00b894", "omp": "#6a4ce2", "pi": "#ee7fac", TURBO3: "#257de0", SNEO3: "#f47230", FORGE: "#6a4ce2", FORGE_UD: "#ee7fac", TUNDRA: "#f2a600", MAGNITUDE: "#ec4647", TURBO81: "#b5651d", "512K": "#257de0", "1M": "#7a9a01"}),
    "dark": dict(bg="#0d1117", ink="#efefef", soft="#9c9c9c", grid="#2b3138", colors={TURBO: "#338ced", SNEO: "#e76624", FITQ: "#00a888", "omp": "#9887ef", "pi": "#e24d8b", TURBO3: "#338ced", SNEO3: "#e76624", FORGE: "#9887ef", FORGE_UD: "#e24d8b", TUNDRA: "#d28e05", MAGNITUDE: "#eb6263", TURBO81: "#c0742c", "512K": "#338ced", "1M": "#8aa80f"}),
}
W = 760


def text(x, y, s, fill, size=13, anchor="start", weight=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'


def page(t, title, sub, height, body):
    return "\n".join([f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" role="img" aria-label="{title}" font-family="system-ui, -apple-system, \'Segoe UI\', Helvetica, Arial, sans-serif">',
                      f'<rect width="{W}" height="{height}" fill="{t["bg"]}"/>', text(24, 32, title, t["ink"], 17, weight=600), text(24, 53, sub, t["soft"]), *body, "</svg>"]) + "\n"


def bars(t, title, sub, groups):
    """groups: (heading, largest value of its scale, [(series, value, label)]). Each group has its own baseline."""
    y, body, x0, width = 82, [], 190, 400
    for heading, top, series in groups:
        body.append(text(24, y, heading, t["ink"], weight=600)); y += 12; start = y
        for key, value, label in series:
            w = width * value / top; r = min(4, w)
            body.append(text(x0 - 10, y + 13, NAMES[key], t["soft"], anchor="end"))
            if w: body.append(f'<path d="M{x0} {y}h{w - r:.1f}a{r:.1f} {r:.1f} 0 0 1 {r:.1f} {r:.1f}v{18 - 2 * r:.1f}a{r:.1f} {r:.1f} 0 0 1 -{r:.1f} {r:.1f}h-{w - r:.1f}z" fill="{t["colors"][key]}"/>')
            body.append(text(x0 + w + 8, y + 13, label, t["ink"])); y += 22
        body.append(f'<path d="M{x0} {start - 3}V{y}" stroke="{t["soft"]}"/>')
        y += 28
    return page(t, title, sub, y - 16, body)


def lines(t, title, sub, top, step, series, note):
    """series: (key, [value or None for each context size]). Labels of lines that end close together are pushed apart."""
    x0, x1, y0, y1 = 64, 560, 290, 84; body = []; ends = {}; low = 0
    px = lambda i: x0 + 24 + (x1 - x0 - 48) * (TARGET_SIZES[i] - TARGET_SIZES[0]) / (TARGET_SIZES[-1] - TARGET_SIZES[0]); py = lambda v: y0 - (y0 - y1) * v / top
    for v in range(0, top + 1, step): body += [f'<path d="M{x0} {py(v):.1f}H{x1}" stroke="{t["grid"]}"/>', text(x0 - 8, py(v) + 4, v, t["soft"], 12, "end")]
    for i, z in enumerate(TARGET_SIZES): body.append(text(px(i), y0 + 20, f"{z // 1000}K", t["soft"], 12, "middle"))
    body.append(text((x0 + x1) / 2, y0 + 40, "tokens already in the context", t["soft"], 12, "middle"))
    for key, values in sorted((s for s in series if s[1][-1]), key=lambda s: -s[1][-1]): low = ends[key] = max(y0 - (y0 - y1) * values[-1] / top, low + 38 if low else 0)
    for key, values in series:
        pts = [(px(i), py(v)) for i, v in enumerate(values) if v]; c = t["colors"][key]
        body.append(f'<path d="M{" L".join(f"{x:.1f} {y:.1f}" for x, y in pts)}" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
        body += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{c}" stroke="{t["bg"]}" stroke-width="2"/>' for x, y in pts]
        x, y = pts[-1]; y = ends.get(key, y); last = f"{values[len(pts) - 1]:.0f} tok/s"
        body += [text(x + 12, y + (4 if len(pts) == 3 else 22), NAMES[key], t["ink"], weight=600), text(x + 12, y + (20 if len(pts) == 3 else 38), last if len(pts) == 3 else note, t["soft"], 12)]
    return page(t, title, sub, 346, body)


def share(runs): return sum(r["passed"] for r in runs), len(runs)


def round_(keys, watts, lined, note=""):
    """The four charts of one round: the setups measured at the same power limit."""
    data = {k: read(ROOT / "results" / k) for k in keys}; ctx = {k: rows(ROOT / "results" / k, "context.jsonl") for k in data}
    of = lambda k, z, kind: [r for r in ctx[k] if r.get("size") == z and r["kind"] == kind]
    agent = [("Runs passed, of 22", 22, [(k, *(lambda p, n: (p, tested(p, n)))(*share(d["agent"]))) for k, d in data.items()]),
             ("Minutes to do each task once", 16, [(k, d["minutes"], f"{d['minutes']:.1f} min") for k, d in data.items()])]
    cold = {(k, z): next(r["ttft"] for r in of(k, z, "recall") if r["cold"]) / 60 for k in data for z in TARGET_SIZES}
    writing = [(k, [st.mean([r["tps"] for r in of(k, z, "write") if r["tps"]] or [0]) or None for z in TARGET_SIZES]) for k in lined]
    look = {(k, z): sum(r["correct"] for r in of(k, z, "recall")) for k in data for z in TARGET_SIZES}
    tag, at = "" if watts == 300 else f"-{watts}w", f", at {watts} W"
    return {
        f"agent-tasks{tag}": lambda t: bars(t, "Agent tasks: how many pass, and how long they take", "Same six tasks, omp, thinking high, temperature 0" + at, agent),
        f"writing-speed{tag}": lambda t: lines(t, "Writing slows down as the context fills", "Mean tokens per second over 16 requests, by how full the context is" + at, 300, 100, writing, note),
        f"cold-read{tag}": lambda t: bars(t, "Reading the whole context from zero", "Minutes until the first token, nothing cached" + at, [(f"{z // 1000}K tokens", 16, [(k, cold[k, z], f"{cold[k, z]:.1f} min") for k in data]) for z in TARGET_SIZES]),
        f"lookalike-facts{tag}": lambda t: bars(t, "The fuller the context, the more lookalike facts get lost", "Found, of 20. Every setup here found 20 of 20 distinct facts at every size", [(f"{z // 1000}K tokens", 20, [(k, look[k, z], tested(look[k, z])) for k in data]) for z in TARGET_SIZES]),
    }


def later():
    """Setups tested after the 300 W round, each against glimmer-turbo-win at the same limit."""
    data = {k: read(ROOT / "results" / k) for k in (TURBO3, TUNDRA, MAGNITUDE, TURBO81)}; ctx = {k: rows(ROOT / "results" / k, "context.jsonl") for k in data}
    speed = lambda k, z: st.mean(r["tps"] for r in ctx[k] if r["size"] == z and r["kind"] == "write" and r["tps"])
    minutes = lambda k, z: next(r["ttft"] for r in ctx[k] if r["size"] == z and r.get("cold")) / 60
    tundra = [(k, [speed(k, z) for z in TARGET_SIZES]) for k in (TURBO3, TUNDRA)]; pair = (TURBO3, MAGNITUDE)
    other = [("Runs passed, of 22", 22, [(k, *(lambda p, n: (p, tested(p, n)))(*share(data[k]["agent"]))) for k in pair]),
             ("Minutes to do each task once", 80, [(k, data[k]["minutes"], f"{data[k]['minutes']:.1f} min") for k in pair]),
             ("Writing with 240K tokens in the context", 260, [(k, speed(k, 240000), f"{speed(k, 240000):.0f} tok/s") for k in pair])]
    cold = [(f"{z // 1000}K tokens", 14, [(k, minutes(k, z), f"{minutes(k, z):.1f} min") for k in (TURBO3, TUNDRA)]) for z in TARGET_SIZES]
    hard = {k: [r for r in data[k]["agent"] if r["task"] == "f_hard"] + rows(ROOT / "results" / k / "extra", "agent-f_hard-more-reps.jsonl") for k in (TURBO3, TURBO81)}
    versions = [("Runs passed, of 22", 22, [(k, *(lambda p, n: (p, tested(p, n)))(*share(data[k]["agent"]))) for k in hard]),
                ("f_hard alone, 15 runs", 15, [(k, *(lambda p, n: (p, tested(p, n)))(*share(hard[k]))) for k in hard]),
                ("Minutes to do each task once", 10, [(k, data[k]["minutes"], f"{data[k]['minutes']:.1f} min") for k in hard])]
    big = {z: rows(ROOT / "results" / TURBO3 / "extra", f"context-1m-window-{z}k.jsonl") for z in (480, 960)}
    read_1m = {z: next(r["ttft"] for r in v if r.get("cold")) / 60 for z, v in big.items()}; write_1m = {z: st.mean(r["tps"] for r in v if r["kind"] == "write" and r["tps"]) for z, v in big.items()}
    window = [("Reading 480K tokens from zero", 42, [("512K", minutes(TURBO3, 480000), f"{minutes(TURBO3, 480000):.1f} min"), ("1M", read_1m[480], f"{read_1m[480]:.1f} min")]),
              ("Reading 960K tokens from zero", 42, [("1M", read_1m[960], f"{read_1m[960]:.1f} min")]),
              ("Writing with 480K in the context", 180, [("512K", speed(TURBO3, 480000), f"{speed(TURBO3, 480000):.0f} tok/s"), ("1M", write_1m[480], f"{write_1m[480]:.0f} tok/s")]),
              ("Writing with 960K in the context", 180, [("1M", write_1m[960], f"{write_1m[960]:.0f} tok/s")])]
    return {
        "turbo-versions": lambda t: bars(t, "The newer version is just as fast and passes less", "glimmer-turbo-win, same model and settings, at 300 W", versions),
        "window-1m": lambda t: bars(t, "A 1M window works, and it is slower", "glimmer-turbo-win v0.6.0, at 300 W. 960K doesn't fit in the 512K window", window),
        "tundra-writing-speed": lambda t: lines(t, "Tundra writes more slowly at every size", "Mean tokens per second over 16 requests, same model file, at 300 W", 300, 100, tundra, ""),
        "tundra-cold-read": lambda t: bars(t, "Tundra takes longer to read from zero", "Minutes until the first token, nothing cached, same model file, at 300 W", cold),
        "magnitude-vs-turbo": lambda t: bars(t, "Another model: Qwen 3.8 Flash Next on Magnitude", "Against Muse Glimmer on glimmer-turbo-win, same tasks and harness, at 300 W", other),
    }


def tested(p, n=20): return f"{p} of {n} ({p / n:.0%})"


def draw():
    extra = ROOT / "results" / TURBO / "extra"
    runs = {"omp": rows(ROOT / "results" / TURBO, "agent.jsonl") + rows(extra, "agent-omp-more-reps.jsonl"), "pi": rows(extra, "agent-pi.jsonl")}
    usual = {h: [r for r in v if r["rep"] <= (5 if r["task"] in ("b_feature", "f_hard") else 3)] for h, v in runs.items()}
    harness = [(name, 1, [(h, p / n, tested(p, n)) for h in runs for p, n in [share([r for r in src[h] if r["task"] in tasks])]])
               for name, src, tasks in (("The usual 22 runs", usual, TASKS), ("b_feature, 10 runs", runs, ["b_feature"]), ("f_hard, 10 runs", runs, ["f_hard"]))]
    figures = {
        **round_((TURBO3, SNEO3, FORGE, FORGE_UD), 300, (TURBO3, SNEO3, FORGE)),
        **round_((TURBO, SNEO, FITQ), 420, (TURBO, SNEO, FITQ), "failed at 480K"),
        **later(),
        "omp-vs-pi": lambda t: bars(t, "Same engine and model, two harnesses", "Runs passed with glimmer-turbo-win v0.6.0, at 420 W", harness),
    }
    return {f"{name}-{mode}.svg": f(t) for name, f in figures.items() for mode, t in THEMES.items()}


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, svg in draw().items(): (OUT / name).write_text(svg, encoding="utf-8", newline="\n")
    print(f"{len(list(OUT.glob('*.svg')))} charts in {OUT.name}/")
