import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest


ROOT = Path(__file__).resolve().parents[1]
BINARY = b"\xff\x00binary content\n"
OTHER = b"another tiny file\n"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/data.bin":
            content = BINARY
        elif self.path == "/other.txt":
            content = OTHER
        elif self.path == "/urls.txt":
            base_url = f"http://127.0.0.1:{self.server.server_port}"
            content = f"{base_url}/data.bin\n{base_url}/other.txt\n".encode()
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format, *args):
        pass


class InputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.outdir = self.directory / "results"

    def run_pipeline(self, *args):
        return subprocess.run(
            [
                os.environ.get("NEXTFLOW", "nextflow"),
                "run",
                str(ROOT / "main.nf"),
                "-work-dir",
                str(self.directory / "work"),
                "--outdir",
                str(self.outdir),
                *args,
            ],
            cwd=self.directory,
            env={**os.environ, "NXF_ANSI_LOG": "false"},
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=180,
        )

    def assert_download(self, result):
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual((self.outdir / "data.bin").read_bytes(), BINARY)

    def test_single_url_downloads_binary(self):
        self.assert_download(self.run_pipeline("--url", f"{self.base_url}/data.bin"))

    def test_single_url_obeys_pattern(self):
        result = self.run_pipeline("--url", f"{self.base_url}/data.bin", "--pattern", r"\.txt$")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertFalse((self.outdir / "data.bin").exists())

    def test_local_list_still_downloads(self):
        url_list = self.directory / "urls.txt"
        url_list.write_text(
            f"# comment\n\n{self.base_url}/data.bin\n"
            f"{self.base_url}/other.txt\n{self.base_url}/data.bin\n"
        )
        self.assert_download(self.run_pipeline("--urls", str(url_list)))
        self.assertEqual((self.outdir / "other.txt").read_bytes(), OTHER)

    def test_remote_list_still_downloads(self):
        self.assert_download(self.run_pipeline("--urls", f"{self.base_url}/urls.txt"))
        self.assertEqual((self.outdir / "other.txt").read_bytes(), OTHER)

    def test_exactly_one_input_is_required(self):
        for args in ((), ("--url", f"{self.base_url}/data.bin", "--urls", "urls.txt")):
            with self.subTest(args=args):
                result = self.run_pipeline(*args)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("Please provide exactly one of --url", result.stdout)


if __name__ == "__main__":
    unittest.main()
