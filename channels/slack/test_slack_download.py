"""download saves a Slack file under the name the bridge sends, Unicode names included.

macOS puts U+202F (narrow no-break space) before AM/PM in every screenshot name. An RFC 6266 header carries it only
in `filename*=UTF-8''<percent-encoded>`, beside an ASCII `filename=` fallback. A real local HTTP server sends the
headers, so the test reads what urllib hands the client.

Run: python3 -m unittest test_slack_download   (from this directory)
"""
import contextlib
import http.server
import io
import os
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slack_bridge as S

MAC_NAME = "Screenshot 2026-12-10 at 11.00.35 AM.png"
RFC6266 = ("attachment; filename=\"Screenshot 2026-12-10 at 11.00.35_AM.png\"; "
           "filename*=UTF-8''Screenshot%202026-12-10%20at%2011.00.35%E2%80%AFAM.png")


class Download(unittest.TestCase):
    def serve(self, disposition):
        body = b"\x89PNG fake"

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                if disposition is not None:
                    self.send_header("Content-Disposition", disposition)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format, *args):
                del format, args

        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        out = Path(tempfile.mkdtemp(prefix="slack-download-"))
        self.addCleanup(shutil.rmtree, out, True)
        cfg = S.Config(None, Path("."), f"http://127.0.0.1:{server.server_port}", "k")
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            S.download_file(cfg, "F0CQXT4J7PH", None, out)
        saved = sorted(p.name for p in out.iterdir())
        self.assertEqual(printed.getvalue().strip(), str(out / saved[0]))
        self.assertEqual((out / saved[0]).read_bytes(), body)
        return saved

    def test_rfc6266_name_with_a_narrow_no_break_space_is_decoded(self):
        self.assertEqual(self.serve(RFC6266), [MAC_NAME])

    def test_extended_name_wins_whichever_order_the_parameters_come_in(self):
        reordered = ("attachment; filename*=UTF-8''Screenshot%202026-12-10%20at%2011.00.35%E2%80%AFAM.png; "
                     "filename=\"fallback.png\"")
        self.assertEqual(self.serve(reordered), [MAC_NAME])

    def test_plain_quoted_name_still_works(self):
        self.assertEqual(self.serve('attachment; filename="report q4.pdf"'), ["report q4.pdf"])

    def test_no_name_falls_back_to_the_file_id(self):
        self.assertEqual(self.serve("attachment"), ["F0CQXT4J7PH"])
        self.assertEqual(self.serve(None), ["F0CQXT4J7PH"])

    def test_a_path_in_the_name_never_leaves_the_output_folder(self):
        self.assertEqual(self.serve("attachment; filename*=UTF-8''..%2F..%2Fevil.png"), ["evil.png"])
        self.assertEqual(self.serve("attachment; filename*=UTF-8''..%5C..%5Cevil.png"), ["evil.png"])
        self.assertEqual(self.serve('attachment; filename=".."'), ["F0CQXT4J7PH"])


if __name__ == "__main__":
    unittest.main()
