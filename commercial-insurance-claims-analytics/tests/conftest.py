import json, os, sqlite3, sys
import pytest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python")); sys.path.insert(0, os.path.join(ROOT, "database"))

@pytest.fixture(scope="session")
def root(): return ROOT

@pytest.fixture(scope="session")
def cfg(): return json.load(open(os.path.join(ROOT, "config", "project.json")))

@pytest.fixture(scope="session")
def con():
    c = sqlite3.connect(os.path.join(ROOT, "database", "insurance.sqlite")); c.execute("PRAGMA foreign_keys=ON"); yield c; c.close()
