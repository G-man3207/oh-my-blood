import os, subprocess, sys

sys.path.insert(0, os.environ["WORK"])
from tinydb import TinyDB, where
from tinydb.storages import MemoryStorage

CAUSE = ("return QueryInstance(lambda value: self(value) or other(value), hashval)",)


def rows():
    db = TinyDB(storage=MemoryStorage)
    db.insert_multiple({"a": a, "b": b} for a in (0, 1) for b in (0, 1))
    return db


def test_either_after_both():
    db, a, b = rows(), where("a") == 1, where("b") == 1
    assert len(db.search(a & b)) == 1 and len(db.search(a | b)) == 3 and len(db.search(a & b)) == 1
    assert len(db.search(b | a)) == 3 and len(db.search(~(a | b))) == 1 and len(db.search(~(a & b))) == 3


def test_equal_queries_still_share_a_cache_entry():
    a, b = where("a") == 1, where("b") == 1
    assert hash(a | b) == hash(b | a) and (a | b) == (b | a) and (a & b) == (b & a) and (a | b) != (a & b)
    db = rows()
    db.search(a | b)
    db.search(b | a)
    assert len(db.table("_default")._query_cache) <= 1 and db.table("_default")._query_cache.capacity == 10


def test_a_new_test_catches_the_bug(tmp_path):
    """Puts the bug back under the agent's own tests."""
    subprocess.run(["cp", "-r", os.environ["WORK"], tmp_path / "w"], check=True)
    subprocess.run(["cp", os.environ["BROKEN"], tmp_path / "w/tinydb/queries.py"], check=True)
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-c", "/dev/null", "--rootdir", ".", "tests"], cwd=tmp_path / "w", capture_output=True, text=True)
    assert p.returncode == 1 and "failed" in p.stdout, p.stdout[-500:]
