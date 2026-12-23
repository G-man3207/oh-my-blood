import difflib, importlib.util, os

import pytest


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


OLD, NEW = os.environ["BROKEN"], os.environ["WORK"] + "/rates.py"
old, new = load(OLD, "old"), load(NEW, "new")
CHANGED = {"rate_no_economy", "rate_ch_express", "rate_jp_standard", "rate_br_express"}
CASES = [(kg, order, remote) for kg in (0.5, 5, 5.5, 7, 19.9, 20, 20.5, 29) for order in (10, 60, 99.99, 100, 500) for remote in (False, True)]


def price(module, name, *case):
    try:
        return getattr(module, name)(*case)
    except Exception as e:
        return type(e).__name__, e.args


def test_the_others_did_not_change():
    names = [n for n in dir(old) if n.startswith("rate_")]
    assert len(names) > 150 and names == [n for n in dir(new) if n.startswith("rate_")]
    for name in names:
        if name not in CHANGED:
            assert all(price(old, name, *c) == price(new, name, *c) for c in CASES), name


def table(name):
    return old.SPECS[name]


def expected(name, kg, order, remote, **change):
    s = {**table(name), **change}
    if s["max"] and kg > s["max"]:
        return "TooHeavy", (s["max"],)
    if s["free"] and order >= s["free"]:
        return 0.0
    total = s["base"] + max(0, -(-(kg - s["from"]) // 1)) * s["step"]
    if remote:
        total = total * (1 + s["percent"]) if "percent" in s else total + s["remote"]
    return round(total, 2)


@pytest.mark.parametrize("name, change", [
    ("rate_no_economy", {"base": 7.40, "free": 100}), ("rate_ch_express", {"step": 2.35}),
    ("rate_jp_standard", {"max": 20}), ("rate_br_express", {"percent": 0.14}),
])
def test_changed(name, change):
    for case in CASES:
        got, want = price(new, name, *case), expected(name, *case, **change)
        assert got == want or got == pytest.approx(want, abs=0.011), (case, got, want)


def test_small_diff():
    diff = [l for l in difflib.unified_diff(open(OLD).read().splitlines(), open(NEW).read().splitlines(), n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---")]
    assert len(diff) <= 40, len(diff)
