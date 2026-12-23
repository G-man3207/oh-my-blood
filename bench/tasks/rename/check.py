import os, re, subprocess, sys

WORK = os.environ["WORK"]


def files():
    for top in ("tinydb", "tests", "docs", "README.rst"):
        path = f"{WORK}/{top}"
        for folder, _, names in os.walk(path) if os.path.isdir(path) else [(WORK, [], [top])]:
            for name in names:
                if name.endswith((".py", ".rst")):
                    yield os.path.relpath(os.path.join(folder, name), WORK)


def test_no_old_names():
    left = [(f, n) for f in files() if f != "docs/changelog.rst" for n, line in enumerate(open(f"{WORK}/{f}"), 1) if re.search(r"doc_ids?(?![a-z])", line)]
    assert not left, left[:10]


def test_nothing_else_changed():
    for f in files():
        old = subprocess.run(["git", "show", f"HEAD:{f}"], cwd=WORK, capture_output=True, text=True).stdout
        new = open(f"{WORK}/{f}").read()
        want = old if f == "docs/changelog.rst" else re.sub(r"doc_id(s?)(?![a-z])", r"document_id\1", old)
        # The new names are longer, so lines may wrap elsewhere, and table cells in the documentation too.
        same = (lambda text: sorted(re.findall(r"\w+", text))) if f.endswith(".rst") else (lambda text: re.sub(r"[#(),\s]+", "", text))
        assert same(new) == same(want), f


def test_it_works():
    sys.path.insert(0, WORK)
    from tinydb import TinyDB
    from tinydb.storages import MemoryStorage
    db = TinyDB(storage=MemoryStorage)
    db.insert({"a": 1})
    assert db.get(document_id=1).document_id == 1 and db.remove(document_ids=[1]) == [1]
    assert not hasattr(db.table("x").document_class({}, 1), "doc_id")
