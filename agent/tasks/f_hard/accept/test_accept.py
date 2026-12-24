import difflib, random, unittest
from patchlib import PatchError, apply_patch as ap


def H(a, b, *hunks): return f"--- {a}\n+++ {b}\n" + "".join(hunks)


def mk(a, b, name="f", n=3):
    out = []
    for l in difflib.unified_diff([x + "\n" for x in a.split("\n")[:-1]] + ([a.split("\n")[-1]] if a.split("\n")[-1] else []),
                                  [x + "\n" for x in b.split("\n")[:-1]] + ([b.split("\n")[-1]] if b.split("\n")[-1] else []), "a/" + name, "b/" + name, n=n):
        out.append(l if l.endswith("\n") else l + "\n\\ No newline at end of file\n")
    return "".join(out)


class T(unittest.TestCase):
    def bad(self, files, patch, file=0, hunk=0, **k):
        before = dict(files)
        with self.assertRaises(PatchError) as c: ap(files, patch, **k)
        self.assertEqual(files, before)
        if file != 0: self.assertEqual(c.exception.file, file)
        if hunk != 0: self.assertEqual(c.exception.hunk, hunk)

    def test_basic_and_reverse(self):
        a, b = "1\n2\n3\n", "1\nX\n3\n"; f = {"f": a, "g": "z"}
        self.assertEqual(ap(f, "junk\n" + mk(a, b)), {"f": b, "g": "z"}); self.assertEqual(f["f"], a)
        self.assertEqual(ap({"f": b}, mk(a, b), reverse=True), {"f": a})

    def test_random_roundtrip(self):
        r = random.Random(7)
        for _ in range(400):
            a = [r.choice(["a", "b", "", "-- x", "++ y", "c\x0cd", "e\r", "\\ z"]) for _ in range(r.randint(0, 14))]; b = list(a)
            for _ in range(r.randint(1, 4)):
                i = r.randint(0, len(b)); b[i:i + r.randint(0, 2)] = [r.choice(["n", "-- q", "", "a"]) for _ in range(r.randint(0, 2))]
            ta, tb = ("\n".join(x) + ("\n" if x and r.random() < .6 else "") for x in (a, b))
            if ta == tb: continue
            for n in (0, 1, 3):
                p = mk(ta, tb, n=n); self.assertEqual(ap({"f": ta}, p), {"f": tb}, p); self.assertEqual(ap({"f": tb}, p, reverse=True), {"f": ta}, p)

    def test_header_lookalike(self):
        p = H("a/f", "b/f", "@@ -1,2 +1,2 @@\n--- x\n+++ y\n k\n"); self.assertEqual(ap({"f": "-- x\nk\n"}, p), {"f": "++ y\nk\n"})

    def test_timestamp_default_count_empty_context(self):
        p = H("a/d/f\t2020", "b/d/f\t2021", "@@ -2 +2 @@ def x():\n-b\n+B\n"); self.assertEqual(ap({"d/f": "a\nb\n"}, p), {"d/f": "a\nB\n"})
        p = H("a/f", "b/f", "@@ -1,3 +1,3 @@\n a\n\n-c\n+C\n"); self.assertEqual(ap({"f": "a\n\nc\n"}, p), {"f": "a\n\nC\n"})

    def test_offset_search(self):
        p = H("a/f", "b/f", "@@ -3 +3 @@\n-x\n+Y\n")
        self.assertEqual(ap({"f": "x\nq\nq\nq\nx\n"}, p)["f"], "Y\nq\nq\nq\nx\n")
        self.assertEqual(ap({"f": "q\nq\nq\nx\nx\n"}, p)["f"], "q\nq\nq\nY\nx\n")
        self.bad({"f": "q\nq\n"}, p, "f", 1)

    def test_shift_carries(self):
        p = H("a/f", "b/f", "@@ -1 +1 @@\n-a\n+A\n@@ -3 +3 @@\n-x\n+Y\n")
        self.assertEqual(ap({"f": "0\n0\na\nx\nx\n"}, p)["f"], "0\n0\nA\nx\nY\n")

    def test_no_overlap(self):
        p = H("a/f", "b/f", "@@ -1 +1 @@\n-x\n+Y\n@@ -2 +2 @@\n-x\n+Z\n")
        self.bad({"f": "x\nq\n"}, p, "f", 2); self.assertEqual(ap({"f": "q\nx\nx\n"}, p)["f"], "q\nY\nZ\n")

    def test_zero_count(self):
        ins = lambda s: H("a/f", "b/f", f"@@ -{s},0 +{s + 1} @@\n+N\n")
        self.assertEqual(ap({"f": "a\nb\n"}, ins(0))["f"], "N\na\nb\n"); self.assertEqual(ap({"f": "a\nb\n"}, ins(1))["f"], "a\nN\nb\n")
        self.assertEqual(ap({"f": "a\nb\n"}, ins(2))["f"], "a\nb\nN\n"); self.bad({"f": "a\nb\n"}, ins(3), "f", 1)

    def test_newline_must_match(self):
        p = H("a/f", "b/f", "@@ -1 +1 @@\n-a\n+b\n\\ No newline at end of file\n")
        self.assertEqual(ap({"f": "a\n"}, p), {"f": "b"}); self.bad({"f": "a"}, p, "f", 1); self.assertEqual(ap({"f": "b"}, p, reverse=True), {"f": "a\n"})

    def test_create_delete_rename(self):
        c = H("/dev/null", "b/n", "@@ -0,0 +1,2 @@\n+a\n+b\n"); self.assertEqual(ap({}, c), {"n": "a\nb\n"}); self.bad({"n": ""}, c, "n", None)
        self.assertEqual(ap({"n": "a\nb\n"}, c, reverse=True), {}); self.bad({"n": "a\nb\nc\n"}, c, "n", reverse=True)
        d = H("a/n", "/dev/null", "@@ -1 +0,0 @@\n-a\n"); self.assertEqual(ap({"n": "a\n"}, d), {}); self.bad({"n": "a\nz\n"}, d, "n"); self.bad({}, d, "n", None)
        m = H("a/o", "b/p", "@@ -1 +1 @@\n-a\n+b\n"); self.assertEqual(ap({"o": "a\n"}, m), {"p": "b\n"}); self.bad({"o": "a\n", "p": ""}, m, "o", None)
        self.assertEqual(ap({"p": "b\n"}, m, reverse=True), {"o": "a\n"})

    def test_atomic_and_sequence(self):
        good, bad = H("a/f", "b/f", "@@ -1 +1 @@\n-a\n+b\n"), H("a/g", "b/g", "@@ -1 +1 @@\n-a\n+b\n")
        self.bad({"f": "a\n", "g": "z\n"}, good + bad, "g", 1)
        self.assertEqual(ap({"f": "a\n"}, good + H("a/f", "b/f", "@@ -1 +1 @@\n-b\n+c\n")), {"f": "c\n"})

    def test_syntax_errors(self):
        for body in ("@@ -1,2 +1,2 @@\n a\n", "@@ -1 +1 @@\n*a\n", "@@ bogus @@\n-a\n+b\n", "@@ -1 +1 @@\n-a\n+b\n+c\n"):
            self.bad({"f": "a\n"}, H("a/f", "b/f", body), "f", 1)
        self.bad({}, ""); self.bad({}, "hello\n")


if __name__ == "__main__":
    unittest.main()
