import datetime, json, os, subprocess, sys

import pytest

APP = os.path.join(os.environ["WORK"], "expenses.py")


@pytest.fixture
def run(tmp_path):
    def run(*args, ok=True):
        p = subprocess.run([sys.executable, APP, *args], cwd=tmp_path, capture_output=True, text=True, timeout=20)
        assert p.returncode == (0 if ok else 2), (args, p.returncode, p.stdout, p.stderr)
        assert ok or (p.stderr.strip() and not p.stdout.strip() and "Traceback" not in p.stderr)
        return p.stdout
    run.dir = tmp_path
    return run


def test_add_and_list(run):
    assert run("list") == ""
    assert run("add", "12.5", "Food", "--date", "2024-03-02", "--note", "two pizzas").strip() == "Added #1"
    assert run("add", "3", "bus", "--date", "2024-03-01").strip() == "Added #2"
    assert run("add", "7.05", "FOOD", "--date", "2024-02-28").strip() == "Added #3"
    rows = [r.split("\t") for r in run("list").splitlines()]
    assert [r[:4] for r in rows] == [["3", "2024-02-28", "7.05", "food"], ["2", "2024-03-01", "3.00", "bus"], ["1", "2024-03-02", "12.50", "food"]]
    assert rows[2][4] == "two pizzas"
    assert [r.split("\t")[0] for r in run("list", "--category", "fOOd", "--month", "2024-03").splitlines()] == ["1"]
    assert run("list", "--month", "2020-01") == ""


def test_default_date_is_today(run):
    run("add", "1", "x")
    assert run("list").split("\t")[1] == datetime.date.today().isoformat()


def test_totals_are_exact_and_sorted(run):
    for amount, category in [("0.10", "b"), ("0.20", "b"), ("0.30", "a"), ("1.10", "c"), ("2.20", "c")]:
        run("add", amount, category, "--date", "2024-05-05")
    run("add", "99", "d", "--date", "2024-06-01")
    assert run("total", "--month", "2024-05") == "c\t3.30\na\t0.30\nb\t0.30\nTOTAL\t3.90\n"
    assert run("total").splitlines()[0] == "d\t99.00"


def test_empty_total(run):
    assert run("total") == "TOTAL\t0.00\n"


def test_ids_are_never_reused(run):
    run("add", "1", "a")
    run("add", "2", "a")
    assert run("remove", "2").strip() == "Removed #2"
    assert run("add", "3", "a").strip() == "Added #3"
    run("remove", "1")
    run("remove", "3")
    assert run("add", "3", "a").strip() == "Added #4"


@pytest.mark.parametrize("args", [
    ("add", "0", "a"), ("add", "-1", "a"), ("add", "1.234", "a"), ("add", "abc", "a"), ("add", "nan", "a"), ("add", "inf", "a"),
    ("add", "1", "a", "--date", "2024-02-30"), ("add", "1", "a", "--date", "yesterday"),
    ("list", "--month", "2024-13"), ("total", "--month", "x"), ("remove", "9"), ("remove", "x"), ("dance",),
])
def test_mistakes_change_nothing(run, args):
    run("add", "5", "a", "--date", "2024-01-01")
    before = (run.dir / "expenses.json").read_bytes()
    run(*args, ok=False)
    assert (run.dir / "expenses.json").read_bytes() == before


def test_broken_file_is_left_alone(run):
    path = run.dir / "mine.json"
    path.write_text("{oops")
    for args in (("list",), ("add", "1", "a"), ("total",)):
        run("--file", str(path), *args, ok=False)
    assert path.read_text() == "{oops"


def test_other_file(run):
    run("--file", "other.json", "add", "1", "a")
    assert json.loads((run.dir / "other.json").read_text()) and not (run.dir / "expenses.json").exists()
