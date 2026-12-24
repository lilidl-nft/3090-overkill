"""Vendor CPython's pure-Python asyncio as `aioloop`, inject 4 bugs, and write the >100K-token prompt."""
import pathlib, re, shutil, sys
src, out = pathlib.Path("/usr/lib/python3.14/asyncio"), pathlib.Path(sys.argv[1])
BUGS = [
 ("queues.py", "                if not self.empty() and not getter.cancelled():\n                    # We were woken up by put_nowait(), but can't take\n                    # the call.  Wake up the next in line.\n                    self._wakeup_next(self._getters)\n", ""),
 ("streams.py", "offset = max(0, buflen + 1 - max_seplen)", "offset = buflen"),
 ("locks.py", """            if fut.done() and not fut.cancelled():
                # Our Future was successfully set to True via _wake_up_next(),
                # but we are not about to successfully acquire(). Therefore we
                # must undo the bookkeeping already done and attempt to wake
                # up someone else.
                self._value += 1
            raise
""", "            raise\n"),
 ("timeouts.py", "if self._task.uncancel() <= self._cancelling and exc_type is not None:", "if self._task.uncancel() < self._cancelling and exc_type is not None:"),
]
SKIP = {"windows_events.py", "windows_utils.py", "proactor_events.py", "__main__.py", "tools.py"}
for name in ("ref", "repo"):
    d = out / name / "aioloop"; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    for f in sorted(src.glob("*.py")):
        if f.name in SKIP: continue
        s = f.read_text().replace("_asyncio", "_aioloop_accel")
        s = re.sub(r"\basyncio\b", "aioloop", s)
        if name == "repo":
            for fn, a, b in BUGS:
                if fn == f.name:
                    if s.count(a) != 1: sys.exit(f"pattern not found once in {fn}: {s.count(a)}")
                    s = s.replace(a, b)
        (d / f.name).write_text(s)
files = sorted((out / "repo" / "aioloop").glob("*.py"))
bundle = "\n".join(f"===== aioloop/{f.name} =====\n{f.read_text()}" for f in files)
head = (out / "PROMPT_HEAD.md").read_text()
(out / "PROMPT.md").write_text(head + "\n\n# Full source of the package\n\n" + bundle + "\n\n# End of source\n\n" + head)
print("files", len(files), "chars", len(bundle))
