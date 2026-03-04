# conftest.py – starts the SandboxLM server for integration tests
import subprocess
import time
import os
import sys
import pytest
import requests

SERVER_HOST = "127.0.0.1"
SERVER_PORT = "8080"
STATUS_URL = f"http://{SERVER_HOST}:{SERVER_PORT}/api/status"

@pytest.fixture(scope="session", autouse=True)
def start_server():
    """Start the SandboxLM FastAPI server in a background process before tests.
    The server is terminated after the test session finishes.
    """
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "api.server:app", "--host", SERVER_HOST, "--port", SERVER_PORT, "--log-level", "warning"], cwd=os.path.abspath(os.path.dirname(__file__)))
    timeout = 30
    start = time.time()
    while True:
        try:
            r = requests.get(STATUS_URL, timeout=2)
            if r.ok:
                break
        except Exception:
            pass
        if time.time() - start > timeout:
            proc.kill()
            raise RuntimeError("SandboxLM server failed to start within timeout")
        time.sleep(0.5)
    yield
    if proc.poll() is None:
        try:
            proc.terminate()  # SIGINT is unreliable on Windows
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
