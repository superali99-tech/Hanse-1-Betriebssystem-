import os
import subprocess
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))


def pytest_configure(config):
    config.addinivalue_line("markers", "alone: runs in a process of its own (QtQuick does not survive a second engine in the same one)")


@pytest.hookimpl(tryfirst=True)
def pytest_pyfunc_call(pyfuncitem):
    """A test with @pytest.mark.alone is started once more by itself, its result is what counts."""
    if pyfuncitem.get_closest_marker("alone") is None or os.environ.get("NOVA_TEST_ALONE"):
        return None
    done = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", f"{pyfuncitem.path}::{pyfuncitem.name}"],
                          env=dict(os.environ, NOVA_TEST_ALONE="1"), capture_output=True, text=True, timeout=300)
    if done.returncode == 0 and "1 skipped" in done.stdout:
        pytest.skip("skipped in its own process")
    assert done.returncode == 0 and "1 passed" in done.stdout, done.stdout[-4000:] + done.stderr[-2000:]
    return True
