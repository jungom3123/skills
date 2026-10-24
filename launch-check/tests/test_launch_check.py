"""Self-check: python tests/test_launch_check.py — runs the checker on two fixture sites."""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "launch_check.py")


def run(site):
    out = subprocess.run([sys.executable, SCRIPT, os.path.join(HERE, site), "--json"], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    return {r["no"]: r["status"] for r in json.loads(out)}


good, bad = run("good"), run("bad")
assert all(good[n] == "PASS" for n in range(3, 19)), {n: s for n, s in good.items() if s != "PASS"}
assert good[1] == good[2] == "MANUAL"
for n in (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18):
    assert bad[n] == "FAIL", (n, bad[n])
assert bad[19] == "WARN"
print("ok")
