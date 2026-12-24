"""Offline integrity tests for privacy scanning, report gates, and synthetic audit A/B parser."""
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import privacy
import report
from audit import run_ab


class TestPrivacy(unittest.TestCase):
    def test_catches_paths_ips_emails_and_tokens(self):
        sample = "\n".join(
            [
                r"path=C:\Users\alice\repo",
                "unix=/home/bob/project",
                "lan=http://192.168.1.42:18085/v1",
                "wsl=http://172.24.16.1:18085/v1",
                "ts=http://100.88.12.3:8000",
                "mail=alice@realcompany.io",
                "tok=gho_ABCDEFGHIJKLMNOPQRSTUVWXYZ123456",
            ]
        )
        cats = {f["category"] for f in privacy.scan_text(sample, "sample.txt")}
        self.assertIn("private_windows_path", cats)
        self.assertIn("private_unix_home", cats)
        self.assertIn("private_lan_ip", cats)
        self.assertIn("email_address", cats)
        self.assertIn("secret_token", cats)

    def test_allows_safe_placeholders_and_localhost(self):
        sample = "\n".join(
            [
                "url=http://127.0.0.1:18085/v1",
                "author=dev <12345+dev@users.noreply.github.com>",
                "dummy=jane@example.com",
                r"placeholder=C:\Users\USER\project",
            ]
        )
        self.assertEqual(privacy.scan_text(sample, "safe.txt"), [])

    def test_sanitize_text_redacts_sensitive_values(self):
        raw = r"Error reading C:\Users\alice\file.py from http://172.20.10.2:18085 with Bearer abcdefghijklmnopqrstuv"
        cleaned = privacy.sanitize_text(raw)
        self.assertNotIn("alice", cleaned)
        self.assertNotIn("172.20.10.2", cleaned)
        self.assertNotIn("abcdefghijklmnopqrstuv", cleaned)
        self.assertIn("<user>", cleaned)
        self.assertIn("<private-ip>", cleaned)


class TestReportGates(unittest.TestCase):
    def _write_setup(self, d: pathlib.Path) -> None:
        tpl = json.loads((ROOT / "results/_template/setup.json").read_text(encoding="utf-8"))
        tpl["window"] = 524288
        (d / "setup.json").write_text(json.dumps(tpl), encoding="utf-8")

    def test_full_context_gate_rejects_silent_truncation(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            self._write_setup(d)
            rows = []
            for size in (100000, 240000, 480000):
                for n in range(5):
                    # Engine claims 200 OK at size=480000 but actually only processed 32000 tokens
                    rows.append({"kind": "recall", "size": size, "cold": n == 0, "prompt": 32000, "ttft": 2.0, "correct": True})
            rows.append({"kind": "gpu", "size": 0, "free_min_mib": 1200})
            (d / "context.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
            res = report.read(d)
            self.assertFalse(res["gates"]["full context"])

    def test_full_context_gate_passes_when_real_prompt_reaches_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            self._write_setup(d)
            rows = []
            for size in (100000, 240000, 480000):
                for n in range(5):
                    rows.append({"kind": "recall", "size": size, "cold": n == 0, "prompt": size + 120, "ttft": 10.0, "correct": True})
            rows.append({"kind": "gpu", "size": 0, "free_min_mib": 1100})
            (d / "context.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
            res = report.read(d)
            self.assertTrue(res["gates"]["full context"])


class TestAuditAB(unittest.TestCase):
    def test_self_test_passes(self):
        self.assertEqual(run_ab.self_test(), 0)


if __name__ == "__main__":
    unittest.main()
