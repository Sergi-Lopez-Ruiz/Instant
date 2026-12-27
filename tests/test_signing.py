import base64
import hashlib
import json
from pathlib import Path
import secrets
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import signing as app


class SigningTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="Instant test ")
        self.addCleanup(temp.cleanup)
        self.store = Path(temp.name) / "privado" / "Instant.p12"
        store = patch.object(app, "STORE", self.store)
        store.start()
        self.addCleanup(store.stop)
        self.password = secrets.token_hex(22)
        app.dependencies(False, False)

    def test_local_reuse_and_export(self):
        with patch.object(app, "gh", side_effect=AssertionError("unexpected network")):
            pem, fingerprint = app.certificate(self.store, self.password)
            app.export_local(pem, fingerprint)
            original = self.store.read_bytes()
            self.assertEqual((pem, fingerprint), app.certificate(self.store, self.password))
            app.export_local(pem, fingerprint)
            with self.assertRaises(subprocess.CalledProcessError):
                app.certificate(self.store, self.password + "x")
            self.assertEqual(self.store.read_bytes(), original)
            folder = self.store.parent
            self.assertEqual({f.name for f in folder.iterdir()},
                             {"Instant.p12", "Instant.pem", "Instant-public.pem", "certificate.sha256"})
            self.assertTrue((folder / "Instant-public.pem").read_bytes().startswith(b"-----BEGIN PUBLIC KEY"))
            self.assertEqual(hashlib.sha256(base64.b64decode(b"".join(pem.splitlines()[1:-1]))).hexdigest(),
                             (folder / "certificate.sha256").read_text().strip())
            (folder / "Instant.pem").write_bytes(b"other")
            with self.assertRaises(SystemExit):
                app.export_local(pem, fingerprint)
            self.assertEqual((folder / "Instant.pem").read_bytes(), b"other")

    def test_already_released(self):
        cfg = base64.b64encode(b'versionName = "1.2.3"').decode()
        with patch.dict(app.TOOLS, gh="gh"), patch.object(app.subprocess, "run") as run, \
                patch.object(app, "gh", side_effect=[app.REPO.split("/")[0], "abc", cfg, "v1.2.3"]) as gh:
            run.return_value.returncode = 0
            with self.assertRaises(SystemExit) as result:
                app.check_github()
            self.assertEqual(result.exception.code, 0)
            self.assertFalse(self.store.exists())
            self.assertTrue(all(call.args[0] == "api" for call in gh.call_args_list))

    def test_dispatch_waits_for_apk(self):
        results = [{"workflow_runs": []}, None, {"workflow_runs": [{"id": 42, "html_url": "test"}]},
                   {"status": "completed", "conclusion": "success"},
                   {"draft": False, "html_url": "test", "assets": [{"name": "Instant.apk", "size": 1}]}]
        with patch.object(app, "gh", side_effect=list(map(json.dumps, results))), \
                patch.object(app.time, "sleep"), patch.object(app.os, "startfile", create=True):
            app.dispatch("abc", "v1.2.3")
