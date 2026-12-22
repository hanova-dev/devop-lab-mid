"""Point the portal at a throw-away data directory before any test imports it."""
import os
import tempfile

os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="portal-test-")
