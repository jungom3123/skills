"""Self-check: python tests/test_launch_check.py — runs the checker on two fixture sites."""
import http.server, importlib.util, json, os, subprocess, sys, threading

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "launch_check.py")


def run(site):
    out = subprocess.run([sys.executable, SCRIPT, os.path.join(HERE, site), "--json"], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    return {r["no"]: r["status"] for r in json.loads(out)}


good, bad = run("good"), run("bad")
assert all(good[n] == "PASS" for n in [*range(3, 19), 20, 21, 23, 24]), {n: s for n, s in good.items() if s != "PASS"}
assert good[1] == good[2] == good[22] == bad[22] == "MANUAL"
for n in (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 21, 23, 24):
    assert bad[n] == "FAIL", (n, bad[n])
assert bad[19] == "WARN"
e = {n: run("edge/" + n) for n in ("none", "search", "mixed_import", "mixed_form", "canon")}
assert e["none"][20] == "FAIL" and e["canon"][20] == "FAIL", (e["none"][20], e["canon"][20])
assert e["search"][21] != "FAIL" and e["mixed_import"][24] == "FAIL" and e["mixed_form"][24] == "FAIL"

spec = importlib.util.spec_from_file_location("launch_check", SCRIPT)
lc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lc)
NEXT = {"/a": "/b", "/b": "/c", "/c": "/final"}


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(301 if self.path in NEXT else 200)
        if self.path in NEXT:
            self.send_header("Location", NEXT[self.path])
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *a):
        pass


srv = http.server.HTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_port
hops, st = lc.chain(base + "/a")
assert len(hops) == 4 and hops[-1] == base + "/final" and st == 200, (hops, st)
hops, st = lc.chain(base + "/a", max=2)
assert len(hops) == 3 and 300 <= st < 400, (hops, st)
srv.shutdown()
print("ok")
