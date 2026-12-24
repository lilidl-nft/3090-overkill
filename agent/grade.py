"""grade.py <task> <workdir> -> JSON. Runs hidden tests on a copy, so the run directory stays as the agent left it."""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile
HERE = pathlib.Path(__file__).resolve().parent


def ut(cwd, *args, timeout=90):
    env = dict(os.environ, PYTHONPATH=str(cwd), PYTHONDONTWRITEBYTECODE="1")
    try: p = subprocess.run([sys.executable, "-m", "unittest", *args], cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired: return False, 0, 0, "timeout"
    e = p.stderr; n = int((re.findall(r"Ran (\d+) test", e) or [0])[0]); bad = sum(map(int, re.findall(r"(?:failures|errors)=(\d+)", e)))
    return p.returncode == 0 and n > 0, n, bad, e[-1500:]


def grade(task, work):
    t = HERE / "tasks" / task
    with tempfile.TemporaryDirectory() as tmp:
        w = pathlib.Path(tmp) / "w"; shutil.copytree(work, w, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        if task == "c_tests":
            src = (t / "repo/intervals.py").read_text()
            if (w / "intervals.py").read_text() != src: return dict(passed=False, score=0, detail="intervals.py was modified")
            if not (w / "test_intervals.py").exists(): return dict(passed=False, score=0, detail="no test file")
            ok, n, _, log = ut(w, "test_intervals")
            if not ok: return dict(passed=False, score=0, detail="suite fails on original: " + log[-600:])
            mut = json.loads((t / "accept/mutants.json").read_text()); alive = []
            for i, (a, b) in enumerate(mut):
                assert src.count(a) == 1, (i, src.count(a)); (w / "intervals.py").write_text(src.replace(a, b))
                if ut(w, "test_intervals", timeout=30)[0]: alive.append(i)
            killed = len(mut) - len(alive)
            return dict(passed=killed >= len(mut) - 2, score=round(killed / len(mut), 3), detail=f"{n} tests, survivors {alive}")
        own = True
        if task in ("a_bugfix", "b_feature", "f_hard"): own = ut(w)[0]
        if task == "d_refactor": own = ut(w, "discover", "-s", "tests", "-t", ".")[0]
        for f in (t / "accept").iterdir(): shutil.copy(f, w)
        ok, n, bad, log = ut(w, "test_accept")
        return dict(passed=ok and own, score=round((n - bad) / n, 3) if n else 0, detail="" if ok and own else f"own_tests={own} " + log[-900:])


if __name__ == "__main__": print(json.dumps(grade(sys.argv[1], sys.argv[2])))
