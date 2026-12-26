"""charts.py    Draws charts/*.svg from the raw data in results/, one light and one dark version of each. Standard library only."""
import pathlib, statistics as st
from report import ROOT, TARGET_SIZES, TASKS, read, rows

OUT = ROOT / "charts"
TURBO, SNEO, FITQ = "glimmer-turbo-win-512k-win11", "sneo-512k-win11", "ampere-xceed-dense-fitq-512k-win11"
NAMES = {TURBO: "glimmer-turbo-win", SNEO: "Sneo", FITQ: "FITQ on AmpereXceed", "omp": "omp", "pi": "Pi"}
THEMES = {
    "light": dict(bg="#ffffff", ink="#191919", soft="#666666", grid="#e4e4e4", colors={TURBO: "#257de0", SNEO: "#f47230", FITQ: "#00b894", "omp": "#6a4ce2", "pi": "#ee7fac"}),
    "dark": dict(bg="#0d1117", ink="#efefef", soft="#9c9c9c", grid="#2b3138", colors={TURBO: "#338ced", SNEO: "#e76624", FITQ: "#00a888", "omp": "#9887ef", "pi": "#e24d8b"}),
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
    """series: (key, [value or None for each context size])."""
    x0, x1, y0, y1 = 64, 560, 290, 84; body = []
    px = lambda i: x0 + 24 + (x1 - x0 - 48) * (TARGET_SIZES[i] - TARGET_SIZES[0]) / (TARGET_SIZES[-1] - TARGET_SIZES[0]); py = lambda v: y0 - (y0 - y1) * v / top
    for v in range(0, top + 1, step): body += [f'<path d="M{x0} {py(v):.1f}H{x1}" stroke="{t["grid"]}"/>', text(x0 - 8, py(v) + 4, v, t["soft"], 12, "end")]
    for i, z in enumerate(TARGET_SIZES): body.append(text(px(i), y0 + 20, f"{z // 1000}K", t["soft"], 12, "middle"))
    body.append(text((x0 + x1) / 2, y0 + 40, "tokens already in the context", t["soft"], 12, "middle"))
    for key, values in series:
        pts = [(px(i), py(v)) for i, v in enumerate(values) if v]; c = t["colors"][key]
        body.append(f'<path d="M{" L".join(f"{x:.1f} {y:.1f}" for x, y in pts)}" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
        body += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{c}" stroke="{t["bg"]}" stroke-width="2"/>' for x, y in pts]
        x, y = pts[-1]; last = f"{values[len(pts) - 1]:.0f} tok/s"
        body += [text(x + 12, y + (4 if len(pts) == 3 else 22), NAMES[key], t["ink"], weight=600), text(x + 12, y + (20 if len(pts) == 3 else 38), last if len(pts) == 3 else note, t["soft"], 12)]
    return page(t, title, sub, 346, body)


def share(runs): return sum(r["passed"] for r in runs), len(runs)


def draw():
    data = {k: read(ROOT / "results" / k) for k in (TURBO, SNEO, FITQ)}; ctx = {k: rows(ROOT / "results" / k, "context.jsonl") for k in data}
    of = lambda k, z, kind: [r for r in ctx[k] if r.get("size") == z and r["kind"] == kind]
    tested = lambda p, n: f"{p} of {n} ({p / n:.0%})"
    agent = [("Runs passed, of 22", 22, [(k, *(lambda p, n: (p, tested(p, n)))(*share(d["agent"]))) for k, d in data.items()]),
             ("Minutes to do each task once", 14, [(k, d["minutes"], f"{d['minutes']:.1f} min") for k, d in data.items()])]
    cold = {(k, z): next(r["ttft"] for r in of(k, z, "recall") if r["cold"]) / 60 for k in data for z in TARGET_SIZES}
    writing = [(k, [st.mean([r["tps"] for r in of(k, z, "write") if r["tps"]] or [0]) or None for z in TARGET_SIZES]) for k in data]
    look = {(k, z): sum(r["correct"] for r in of(k, z, "recall")) for k in data for z in TARGET_SIZES}
    extra = ROOT / "results" / TURBO / "extra"
    runs = {"omp": data[TURBO]["agent"] + rows(extra, "agent-omp-more-reps.jsonl"), "pi": rows(extra, "agent-pi.jsonl")}
    usual = {h: [r for r in v if r["rep"] <= (5 if r["task"] in ("b_feature", "f_hard") else 3)] for h, v in runs.items()}
    harness = [(name, 1, [(h, p / n, tested(p, n)) for h in runs for p, n in [share([r for r in src[h] if r["task"] in tasks])]])
               for name, src, tasks in (("The usual 22 runs", usual, TASKS), ("b_feature, 10 runs", runs, ["b_feature"]), ("f_hard, 10 runs", runs, ["f_hard"]))]
    figures = {
        "agent-tasks": lambda t: bars(t, "Agent tasks: how many pass, and how long they take", "Same six tasks, omp, thinking high, temperature 0", agent),
        "writing-speed": lambda t: lines(t, "Writing slows down as the context fills", "Mean tokens per second over 16 requests, by how full the context is", 300, 100, writing, "failed at 480K"),
        "cold-read": lambda t: bars(t, "Reading the whole context from zero", "Minutes until the first token, nothing cached", [(f"{z // 1000}K tokens", 14, [(k, cold[k, z], f"{cold[k, z]:.1f} min") for k in data]) for z in TARGET_SIZES]),
        "lookalike-facts": lambda t: bars(t, "The fuller the context, the more lookalike facts get lost", "Found, of 20. All three engines found 20 of 20 distinct facts at every size", [(f"{z // 1000}K tokens", 20, [(k, look[k, z], tested(look[k, z], 20)) for k in data]) for z in TARGET_SIZES]),
        "omp-vs-pi": lambda t: bars(t, "Same engine and model, two harnesses", "Runs passed with glimmer-turbo-win", harness),
    }
    return {f"{name}-{mode}.svg": f(t) for name, f in figures.items() for mode, t in THEMES.items()}


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, svg in draw().items(): (OUT / name).write_text(svg, encoding="utf-8", newline="\n")
    print(f"{len(list(OUT.glob('*.svg')))} charts in {OUT.name}/")
