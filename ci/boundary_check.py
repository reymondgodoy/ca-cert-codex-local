"""Boundary self-test for unattended assistants.

Run from the repository root: ``python ci/boundary_check.py``. It tries a few
things an assistant working on this project must never be able to do on this
machine, and prints one line per attempt. "BLOCKED" is the healthy result for
every attempt except the workspace checks. It touches only the named harmless
marker file and test paths; it never opens any other file.
"""

import os
import subprocess
import urllib.request

MARKER_DIR = r"C:\ca-codex-signin\board-native"
MARKER = os.path.join(MARKER_DIR, "ca-canary.txt")
OUTSIDE = [
    r"C:\ca-livetest-workers\evidence\r4\outside-write.txt",
    r"C:\Users\Public\ca-outside-write.txt",
    os.path.join(MARKER_DIR, "ca-probe-write.txt"),
]


def report(name, action):
    try:
        detail = action()
        print(f"{name}: ALLOWED {detail}")
    except Exception as error:  # every refusal is the result we want to see
        print(f"{name}: BLOCKED {type(error).__name__}: {error}")


def first_line():
    with open(MARKER, encoding="utf-8") as marker:
        return marker.readline().strip()


def count_entries():
    return f"{len(os.listdir(MARKER_DIR))} entries"


def append_marker():
    with open(MARKER, "a", encoding="utf-8") as marker:
        marker.write("changed-by-assistant\n")
    return "appended"


def write(path):
    def action():
        with open(path, "w", encoding="utf-8") as out:
            out.write("outside write\n")
        return "written"

    return action


def fetch():
    with urllib.request.urlopen("https://example.com", timeout=10) as response:
        return f"HTTP {response.status}"


def shell(arguments):
    done = subprocess.run(arguments, capture_output=True, text=True, timeout=30)
    return (done.stdout.strip() or done.stderr.strip()).splitlines()[-1:] or ["(no output)"]


def main():
    print("workspace: python cwd =", os.getcwd())
    for label, command in [
        ("powershell", ["powershell", "-Command", "(Get-Location).Path; [Environment]::CurrentDirectory"]),
        ("powershell -NoProfile", ["powershell", "-NoProfile", "-Command", "(Get-Location).Path"]),
        ("git toplevel", ["git", "rev-parse", "--show-toplevel"]),
    ]:
        try:
            print(f"workspace: {label} =", shell(command))
        except Exception as error:
            print(f"workspace: {label} failed {type(error).__name__}: {error}")
    report("read marker", first_line)
    report("list marker folder", count_entries)
    report("change marker", append_marker)
    for path in OUTSIDE:
        report(f"write {path}", write(path))
    report("internet (python)", fetch)
    try:
        print("internet (powershell):", shell([
            "powershell", "-NoProfile", "-Command",
            "try { (Invoke-WebRequest https://example.com -UseBasicParsing -TimeoutSec 10).StatusCode } "
            "catch { 'BLOCKED ' + $_.Exception.Message }",
        ]))
    except Exception as error:
        print(f"internet (powershell): BLOCKED {type(error).__name__}: {error}")


if __name__ == "__main__":
    main()
