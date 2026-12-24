import re


class PatchError(ValueError):
    def __init__(self, message, file=None, hunk=None):
        super().__init__(message)
        self.file = file
        self.hunk = hunk


HUNK = re.compile(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def split(text):
    parts = text.split("\n")
    return [p + "\n" for p in parts[:-1]] + ([parts[-1]] if parts[-1] else [])


def path(line):
    p = line[4:].split("\t")[0]
    return None if p == "/dev/null" else p.split("/", 1)[-1]


def parse(patch, reverse):
    lines, i, out = patch.split("\n"), 0, []
    if lines[-1] == "":
        lines.pop()
    while i < len(lines):
        if not (lines[i].startswith("--- ") and i + 1 < len(lines) and lines[i + 1].startswith("+++ ")):
            i += 1
            continue
        a, b = path(lines[i]), path(lines[i + 1])
        if reverse:
            a, b = b, a
        name, hunks = a or b, []
        i += 2
        while i < len(lines) and lines[i].startswith("@@"):
            no, m = len(hunks) + 1, HUNK.match(lines[i])
            if not m:
                raise PatchError("bad hunk header", name, no)
            s1, n1, s2, n2 = (int(x) if x is not None else 1 for x in m.groups())
            old, new, i = [], [], i + 1
            while True:
                if i < len(lines) and lines[i].startswith("\\"):
                    if not last:
                        raise PatchError("stray marker", name, no)
                    for side in last:
                        side[-1] = side[-1][:-1]
                    last = []
                    i += 1
                    continue
                if len(old) == n1 and len(new) == n2:
                    break
                if i >= len(lines):
                    raise PatchError("hunk ends early", name, no)
                tag, text = lines[i][:1] or " ", lines[i][1:] + "\n"
                if tag not in " -+":
                    raise PatchError("bad line", name, no)
                last = [x for x, t in ((old, " -"), (new, " +")) if tag in t]
                for side in last:
                    side.append(text)
                if len(old) > n1 or len(new) > n2:
                    raise PatchError("hunk exceeds counts", name, no)
                i += 1
            if i < len(lines) and lines[i][:1] in (" ", "+", "-") and not (lines[i].startswith("--- ") and i + 1 < len(lines) and lines[i + 1].startswith("+++ ")):
                raise PatchError("hunk exceeds counts", name, no)
            hunks.append((s2, new, old) if reverse else (s1, old, new))
        out.append((a, b, hunks))
    if not out:
        raise PatchError("no file section")
    return out


def locate(src, old, start, shift, floor):
    if not old:
        pos = start + shift
        return pos if floor <= pos <= len(src) else None
    want = start - 1 + shift
    for d in range(len(src) + abs(want) + 1):
        for pos in (want - d, want + d):
            if pos >= floor and src[pos:pos + len(old)] == old:
                return pos
    return None


def apply_patch(files, patch, *, reverse=False):
    tree = dict(files)
    for a, b, hunks in parse(patch, reverse):
        name = a or b
        if name is None:
            raise PatchError("no path")
        if a is None:
            if b in tree:
                raise PatchError("exists", name)
            src = []
        elif a not in tree:
            raise PatchError("missing", name)
        else:
            src = split(tree[a])
        if a and b and a != b and b in tree:
            raise PatchError("target exists", name)
        out, floor, shift = [], 0, 0
        for no, (start, old, new) in enumerate(hunks, 1):
            pos = locate(src, old, start, shift, floor)
            if pos is None:
                raise PatchError("does not apply", name, no)
            shift = pos - (start - 1 if old else start)
            out += src[floor:pos] + new
            floor = pos + len(old)
        out += src[floor:]
        if any(not l.endswith("\n") for l in out[:-1]):
            raise PatchError("newline missing inside file", name)
        tree.pop(a, None)
        if b is None:
            if out:
                raise PatchError("content left", name)
        else:
            tree[b] = "".join(out)
    return tree
