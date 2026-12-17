#!/usr/bin/env python3
# Saitama — test_download_tiles.py
# Copyright 2026 Saitama — GPL-3.0-or-later
#
# Unit tests for download_tiles.py, no network: the response classifier and
# the download loop with a stubbed requests session.
# Run: python3 scripts/test_download_tiles.py

import contextlib
import hashlib
import importlib.util
import io
import os
import tempfile
import unittest
from unittest import mock

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("download_tiles", os.path.join(_here, "download_tiles.py"))
dt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dt)

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
HTML = b"<html><body>Access blocked</body></html>"
BLOCK = PNG + b"blocked"      # stands in for a block image; its MD5 is added per test


class CheckTileResponse(unittest.TestCase):
    def check(self, status, ctype, body):
        headers = {"Content-Type": ctype} if ctype is not None else {}
        return dt.check_tile_response(status, headers, body)

    def test_png_tiles_are_saved(self):
        self.assertEqual(self.check(200, "image/png", PNG), ("save", None))
        self.assertEqual(self.check(200, None, PNG), ("save", None))                     # no header
        self.assertEqual(self.check(200, "application/octet-stream", PNG), ("save", None))
        self.assertEqual(self.check(200, "binary/octet-stream", PNG), ("save", None))

    def test_refusing_statuses_stop(self):
        for status in (401, 403, 418, 429, 451):
            action, stop = self.check(status, "image/png", PNG)
            self.assertEqual(action, "fail")
            self.assertIn(str(status), stop)

    def test_missing_tiles_are_absent(self):
        for status in (204, 404, 410):
            self.assertEqual(self.check(status, "text/html", HTML), ("absent", None))
        self.assertEqual(self.check(200, "image/png", b""), ("absent", None))

    def test_server_errors_fail_without_stopping(self):
        self.assertEqual(self.check(500, None, b""), ("fail", None))
        self.assertEqual(self.check(503, "text/plain", b"busy"), ("fail", None))

    def test_error_page_with_200_stops(self):
        for ctype in ("text/html; charset=utf-8", "application/json", "application/xml"):
            action, stop = self.check(200, ctype, HTML)
            self.assertEqual(action, "fail")
            self.assertIn(ctype.split(";")[0], stop)

    def test_non_png_body_stops(self):
        for body in (HTML, JPEG):
            action, stop = self.check(200, "image/png", body)
            self.assertEqual(action, "fail")
            self.assertIn("not a PNG", stop)

    def test_known_block_image_stops(self):
        with mock.patch.object(dt, "BLOCKED_TILE_MD5", {hashlib.md5(BLOCK).hexdigest()}):
            action, stop = self.check(200, "image/png", BLOCK)
        self.assertEqual(action, "fail")
        self.assertIn("Access blocked", stop)

    def test_listed_hashes(self):
        self.assertIn("8e8d1ff492c2bdae445a83ccdb8e449f", dt.BLOCKED_TILE_MD5)
        self.assertIn("c069a15b2cc2d6b6f527ad09eb93c61a", dt.BLOCKED_TILE_MD5)


class FakeResponse:
    def __init__(self, status, ctype, body):
        self.status_code, self.content = status, body
        self.headers = {"Content-Type": ctype}


class FakeSession:
    """Answers from a list, then with real PNG tiles."""
    def __init__(self, responses):
        self.headers, self.responses, self.calls = {}, list(responses), 0

    def get(self, url, timeout=None):
        self.calls += 1
        return self.responses.pop(0) if self.responses else FakeResponse(200, "image/png", PNG)


def saved_tiles(root):
    return sorted(os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs)


class DownloadLoop(unittest.TestCase):
    def run_with(self, responses, tmp):
        session = FakeSession(responses)
        with mock.patch.object(dt.requests, "Session", lambda: session), \
             mock.patch.object(dt, "RATE_LIMIT_DELAY", 0), \
             contextlib.redirect_stdout(io.StringIO()):
            try:
                dt.download_tiles(tmp, (13, 13), center=(0.0, 0.0), radius_km=10)
                exit_msg = None
            except SystemExit as e:
                exit_msg = str(e)
        return session, exit_msg

    def test_stops_at_first_refusal_and_saves_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            session, msg = self.run_with([FakeResponse(403, "image/png", PNG)], tmp)
            self.assertEqual(session.calls, 1)
            self.assertIn("HTTP 403", msg)
            self.assertEqual(saved_tiles(tmp), [])

    def test_gives_up_after_repeated_failures(self):
        with tempfile.TemporaryDirectory() as tmp:
            session, msg = self.run_with([FakeResponse(503, "text/plain", b"busy")] * 20, tmp)
            self.assertEqual(session.calls, dt.MAX_CONSECUTIVE_ERRORS)
            self.assertIn("in a row", msg)

    def test_missing_tiles_do_not_stop_the_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            session, msg = self.run_with([FakeResponse(404, "text/html", HTML)] * 10, tmp)
            self.assertIsNone(msg)
            self.assertGreater(session.calls, 10)                   # went on past the gap
            self.assertEqual(len(saved_tiles(tmp)), session.calls - 10)

    def test_block_images_from_an_earlier_run_are_fetched_again(self):
        with tempfile.TemporaryDirectory() as tmp, \
             mock.patch.object(dt, "BLOCKED_TILE_MD5", {hashlib.md5(BLOCK).hexdigest()}):
            self.run_with([], tmp)                          # fills the area
            tiles = saved_tiles(tmp)
            for path in tiles[:3]:                          # an older run saved block images
                with open(path, "wb") as f:
                    f.write(BLOCK)
            session, msg = self.run_with([], tmp)
            self.assertIsNone(msg)
            self.assertEqual(session.calls, 3)
            for path in tiles[:3]:
                with open(path, "rb") as f:
                    self.assertEqual(f.read(), PNG)


if __name__ == "__main__":
    unittest.main()
