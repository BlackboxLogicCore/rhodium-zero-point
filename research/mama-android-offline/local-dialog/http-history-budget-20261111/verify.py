"""Exercise the history budget through the existing candidate's two HTTP hops."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

PINS = {
    "check_owner_dialog_candidate_r2.py": "adf22b6ddf9e386c2564a75fbce48370037cb4fb581e93596276f5cb7e7d70ae",
    "rhodium_owner_dialog.py": "56824cb6cad55a6b88a9b53243bc69b93ac2e2b4927174485cee4d2fb55ea74c",
    "index.html": "4182ef7e2ab731c959350009eab4225bc2abdb8ae4d1a4c1fb0e88fa67a2205d",
    "local_model_dialog.py": "5fc636f51a9cf8b86e9c4162b550c9e3c1563c39e085fda33b5393b739dce4bd",
    "test_session_model_dialog.py": "0d08cf8dbd5578722b948384b28e0f88708789aa6f6ffe25255cc3bf77103429",
    "old_session": "53b9c889a915d131cefbd7c64bcedff77c84f2d74b77730dd50b8716e6c3cde5",
    "new_session": "f348ff659e2464f40a70723916901b83e072231825388e08306217de1c91ce22",
}
EXTRA = r'''
    def test_large_escaped_history_through_owner_api(self):
        headers, _ = self.login()
        self.model.answer = '\x01' * 8000
        first, _ = self.post(headers, text='erstes öffentliches Beispiel')
        self.model.answer = '\x02' * 3000
        second, _ = self.post(headers, text='zweites öffentliches Beispiel')
        self.model.answer = 'dritte Antwort'
        third, body = self.post(headers, text='drittes öffentliches Beispiel')
        self.assertEqual((first, second), (200, 200))
        self.assertEqual(self.rules, [])
        if EXPECT_FIXED:
            self.assertEqual(third, 200)
            self.assertTrue(body['history_trimmed'])
            self.assertEqual(body['text'], 'dritte Antwort')
            self.assertEqual(len(self.model.requests), 3)
            messages = self.model.requests[-1]['messages']
            self.assertEqual([m['role'] for m in messages], ['system','user','assistant','user'])
            self.assertEqual([m['content'] for m in messages[1:]],
                ['zweites öffentliches Beispiel', '\x02' * 3000, 'drittes öffentliches Beispiel'])
        else:
            self.assertEqual(third, 502)
            self.assertEqual(body['status'], 'MODEL_FAILED_CLOSED')
            self.assertEqual(len(self.model.requests), 2)
'''


def pinned(path, key=None):
    data = path.read_bytes()
    if sha256(data).hexdigest() != PINS[key or path.name]:
        raise ValueError(f"input hash mismatch for {path.name}")
    return data


def main(older, updated, out):
    candidate = older / "candidate-r2"
    harness = pinned(older / "check_owner_dialog_candidate_r2.py").decode("utf-8-sig")
    harness, _ = harness.split("if __name__=='__main__':", 1)
    payloads = {name: pinned(candidate / name) for name in ("rhodium_owner_dialog.py", "index.html")}
    payloads.update({name: pinned(updated / name) for name in ("local_model_dialog.py", "test_session_model_dialog.py")})
    out.mkdir()
    results = {}
    for name, source, fixed in (("before", candidate, False), ("after", updated, True)):
        root = out / name
        root.mkdir()
        for fname, data in {**payloads, "session_model_dialog.py": pinned(
            source / "session_model_dialog.py", "new_session" if fixed else "old_session")}.items():
            (root / fname).write_bytes(data)
        driver = root / "run.py"
        driver.write_text(harness + EXTRA + f"\nEXPECT_FIXED = {fixed!r}\n" +
                          "unittest.main(verbosity=2, testRunner=unittest.TextTestRunner(stream=sys.stdout, verbosity=2))\n",
                          encoding="utf-8")
        command = [sys.executable, "-B", str(driver), str(root / "rhodium_owner_dialog.py")]
        if not fixed:
            command.append("OwnerDialogIntegration.test_large_escaped_history_through_owner_api")
        result = subprocess.run(command, capture_output=True, timeout=40, check=False,
                                env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        log = result.stdout+result.stderr
        (out / (name + ".log")).write_bytes(log)
        if result.returncode:
            print(log.decode("utf-8", errors="replace"))
            raise RuntimeError(f"{name} fixture failed")
        results[name] = {"exit":result.returncode, "log_sha256":sha256(log).hexdigest(),
                         "case_count":12 if fixed else 1,
                         "http_third_reply":200 if fixed else 502}
    report = {"schema":"rhodium.owner-dialog-http-history-budget.r1",
              "scope":"pinned real Handler and session adapter, simulated identity and model server",
              "script_sha256":sha256(Path(__file__).read_bytes()).hexdigest(),
              "input_sha256":PINS,"results":results}
    data = (json.dumps(report, sort_keys=True, indent=2)+"\n").encode()
    with (out / "REPORT.json").open("xb") as f:
        f.write(data)
    print(json.dumps(report))
    print(sha256(data).hexdigest())


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
