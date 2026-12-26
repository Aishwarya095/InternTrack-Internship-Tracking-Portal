"""
Shared pytest configuration for InternTrack.
Ensures a clean clone running `pytest` initializes/seeds SQLite and starts an
in-process HTTP test server on port 8000 if one is not already running.
"""

import http.server
import os
import socket
import sys
import threading
import pytest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from database.db import init_db
from database.seed_data import seed
from server import InternTrackApiHandler


def _is_port_open(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


@pytest.fixture(scope="session", autouse=True)
def interntrack_test_environment():
    init_db()
    seed()

    if _is_port_open("127.0.0.1", 8000):
        yield
        return

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), InternTrackApiHandler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield
    finally:
        httpd.shutdown()
        httpd.server_close()
