import os, sys

import pytest

sys.path.insert(0, os.environ["WORK"])
from tinydb import TinyDB, where
from tinydb.storages import MemoryStorage


@pytest.fixture
def db():
    db = TinyDB(storage=MemoryStorage)
    db.insert_multiple({"n": n, "even": n % 2 == 0} for n in range(10))
    return db


def ns(docs):
    return [d["n"] for d in docs]


def test_paging(db):
    even = where("even") == True
    assert ns(db.search(even, limit=2)) == [0, 2] and ns(db.search(even, limit=2, offset=2)) == [4, 6]
    assert ns(db.search(even, offset=3)) == [6, 8] and ns(db.search(even, 2, 1)) == [2, 4]
    assert db.search(even, limit=0) == [] and db.search(even, offset=99) == [] and ns(db.search(even, limit=99)) == [0, 2, 4, 6, 8]
    assert ns(db.all(limit=3)) == [0, 1, 2] and ns(db.all(offset=8)) == [8, 9] and ns(db.all(2, 5)) == [5, 6] and db.all(limit=0) == []
    assert ns(db.table("_default").search(even, limit=1)) == [0]


def test_the_cache_keeps_pages_apart(db):
    even = where("even") == True
    assert ns(db.search(even, limit=1)) == [0]
    assert ns(db.search(even)) == [0, 2, 4, 6, 8]
    assert ns(db.search(even, limit=2, offset=1)) == [2, 4]
    assert ns(db.search(even, limit=1)) == [0] and ns(db.search(even)) == [0, 2, 4, 6, 8]
    db.insert({"n": 10, "even": True})
    assert ns(db.search(even, offset=4)) == [8, 10]


def test_cached_results_cannot_be_changed_from_outside(db):
    even = where("even") == True
    db.search(even).clear()
    db.search(even, limit=2).clear()
    assert ns(db.search(even)) == [0, 2, 4, 6, 8] and ns(db.search(even, limit=2)) == [0, 2]


def test_negative(db):
    for bad in ({"limit": -1}, {"offset": -1}):
        with pytest.raises(ValueError):
            db.search(where("n") == 1, **bad)
        with pytest.raises(ValueError):
            db.all(**bad)


def test_stops_early(db):
    tested = []
    db.search(lambda d: tested.append(d["n"]) or True, limit=2, offset=1)
    assert len(tested) <= 4


def test_documented_and_tested():
    work = os.environ["WORK"]
    assert "offset" in open(f"{work}/docs/usage.rst").read()
    assert any("offset" in open(f"{work}/tests/{f}").read() for f in os.listdir(f"{work}/tests") if f.endswith(".py"))
