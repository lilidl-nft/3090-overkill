"""privacy.py [PATHS...]
Scans repository files for personal data, private paths, LAN/Tailscale IPs, real emails, and secrets.
Also provides sanitize_text() so benchmark runners redact sensitive strings before writing JSONL results."""
from __future__ import annotations

import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent

ALLOWED_EMAIL_DOMAINS = (
    "users.noreply.github.com",
    "example.com",
    "example.org",
    "example.net",
    "localhost",
    "invalid",
)
PLACEHOLDER_USERS = {"user", "your_user", "username", "runner", "ubuntu", "bench", "example", "you"}

# Each rule: (category, compiled_regex, optional_filter_fn(match) -> bool indicating real finding)
RULES = [
    (
        "private_windows_path",
        re.compile(r"(?i)\b[A-Z]:\\Users\\([A-Za-z0-9._-]+)"),
        lambda m: m.group(1).lower() not in PLACEHOLDER_USERS,
    ),
    (
        "private_windows_path_fwd",
        re.compile(r"(?i)\b[A-Z]:/Users/([A-Za-z0-9._-]+)"),
        lambda m: m.group(1).lower() not in PLACEHOLDER_USERS,
    ),
    (
        "private_unix_home",
        re.compile(r"(?<![A-Za-z0-9_])/(?:home|Users)/([A-Za-z0-9._-]+)"),
        lambda m: m.group(1).lower() not in PLACEHOLDER_USERS,
    ),
    (
        "private_lan_ip",
        re.compile(
            r"(?<![\d.])("
            r"192\.168\.\d{1,3}\.\d{1,3}"
            r"|10\.\d{1,3}\.\d{1,3}\.\d{1,3}"
            r"|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}"
            r"|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}"
            r")(?![\d.])"
        ),
        lambda _m: True,
    ),
    (
        "secret_token",
        re.compile(
            r"\b(?:gho_[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
            r"|sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{20,}|hf_[A-Za-z0-9]{20,}"
            r"|xox[baprs]-[A-Za-z0-9-]{10,})\b"
            r"|-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"
            r"|(?i:Bearer\s+[A-Za-z0-9._-]{20,})"
        ),
        lambda _m: True,
    ),
    (
        "email_address",
        re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b"),
        lambda m: not any(
            m.group(1).lower() == dom or m.group(1).lower().endswith("." + dom)
            for dom in ALLOWED_EMAIL_DOMAINS
        ),
    ),
]

SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules"}
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".zip", ".gguf", ".bin", ".exe", ".dll", ".pyc"}
SKIP_FILES = {"privacy.py"}


def sanitize_text(text: str) -> str:
    """Redact local user paths, private IPs, and common tokens from captured runner logs."""
    if not text:
        return text
    text = re.sub(r"(?i)([A-Z]:\\Users\\)[A-Za-z0-9._-]+", r"\1<user>", text)
    text = re.sub(r"(?i)([A-Z]:/Users/)[A-Za-z0-9._-]+", r"\1<user>", text)
    text = re.sub(r"(?<![A-Za-z0-9_])(/(?:home|Users)/)[A-Za-z0-9._-]+", r"\1<user>", text)
    text = re.sub(
        r"(?<![\d.])(?:192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3}"
        r"|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3})(?![\d.])",
        "<private-ip>",
        text,
    )
    text = re.sub(
        r"\b(?:gho_|ghp_|github_pat_|sk-|AIza|hf_|xox[baprs]-)[A-Za-z0-9_-]{10,}\b",
        "<redacted-token>",
        text,
    )
    text = re.sub(r"(?i)(Bearer\s+)[A-Za-z0-9._-]{16,}", r"\1<redacted-token>", text)
    return text


def scan_text(text: str, rel_path: str) -> list[dict]:
    findings: list[dict] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for category, pattern, keep in RULES:
            for match in pattern.finditer(line):
                if keep(match):
                    findings.append(
                        {
                            "path": rel_path,
                            "line": lineno,
                            "category": category,
                            "preview": match.group(0)[:8] + "..." if category == "secret_token" else match.group(0),
                        }
                    )
    return findings


def tracked_files(root: pathlib.Path) -> list[pathlib.Path]:
    """Files in git plus new ones not added yet, so a new result is checked before it is committed. Ignored files are left out."""
    try:
        out = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"], stderr=subprocess.DEVNULL)
        return [root / p for p in out.decode("utf-8", "replace").split("\0") if p]
    except Exception:
        return [
            p
            for p in root.rglob("*")
            if p.is_file() and not any(part in SKIP_DIRS for part in p.parts)
        ]


def scan_paths(paths: list[pathlib.Path], root: pathlib.Path = ROOT) -> list[dict]:
    findings: list[dict] = []
    files: list[pathlib.Path] = []
    for p in paths:
        if p.is_dir():
            files.extend(
                f for f in p.rglob("*") if f.is_file() and not any(part in SKIP_DIRS for part in f.parts)
            )
        elif p.is_file():
            files.append(p)
    seen: set[pathlib.Path] = set()
    for f in sorted(files):
        rf = f.resolve()
        if rf in seen or f.suffix.lower() in SKIP_SUFFIXES or f.name in SKIP_FILES:
            continue
        seen.add(rf)
        try:
            rel = str(rf.relative_to(root.resolve())).replace("\\", "/")
        except ValueError:
            rel = str(f)
        if rel.startswith("tests/"):
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        findings.extend(scan_text(text, rel))
    return findings


def main(argv: list[str]) -> int:
    targets = [pathlib.Path(a) for a in argv] if argv else tracked_files(ROOT)
    findings = scan_paths(targets, ROOT)
    if findings:
        print(f"privacy check FAILED ({len(findings)} finding(s)):", file=sys.stderr)
        for item in findings:
            print(f"  {item['path']}:{item['line']} [{item['category']}] {item['preview']}", file=sys.stderr)
        return 1
    print(f"privacy check OK ({len(targets)} file(s) scanned)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
