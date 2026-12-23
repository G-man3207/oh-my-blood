import concurrent.futures, http.client, json, os, socket, subprocess, sys, time

import pytest

APP = os.path.join(os.environ["WORK"], "server.py")


class Server:
    def __init__(self, folder):
        self.folder = folder
        self.start()

    def start(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        self.process = subprocess.Popen([sys.executable, APP, "--port", str(self.port), "--db", str(self.folder / "n.db")], cwd=self.folder, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                socket.create_connection(("127.0.0.1", self.port), 1).close()
                return
            except OSError:
                time.sleep(0.05)
        raise AssertionError("the server never started")

    def stop(self):
        self.process.kill()
        self.process.wait()

    def __call__(self, method, path, body=None, status=200):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.request(method, path, body if isinstance(body, (str, type(None))) else json.dumps(body), {"Content-Type": "application/json"})
        r = c.getresponse()
        raw = r.read()
        c.close()
        assert r.status == status, (method, path, body, r.status, raw[:300])
        if status == 204:
            assert raw == b""
            return None
        assert r.getheader("Content-Type").startswith("application/json")
        answer = json.loads(raw)
        assert status < 400 or answer["error"]
        return answer


@pytest.fixture
def api(tmp_path):
    server = Server(tmp_path)
    yield server
    server.stop()


def test_create_read_and_restart(api):
    note = api("POST", "/notes", {"title": "Milk", "body": "two litres", "tags": ["shop", "home", "shop"]}, 201)
    assert (note["id"], note["title"], note["body"], note["tags"]) == (1, "Milk", "two litres", ["shop", "home"])
    assert note["created"] == note["updated"] and note["created"].endswith("Z")
    assert api("POST", "/notes", {"title": "Bare"}, 201)["tags"] == []
    api.stop()
    api.start()
    assert api("GET", "/notes/1") == note


def test_list_filters_and_pages(api):
    for i in range(25):
        api("POST", "/notes", {"title": f"Note {i}", "body": "Åre 100%" if i == 3 else "a_b" if i == 4 else "axb", "tags": ["even"] if i % 2 == 0 else ["evening"]}, 201)
    page = api("GET", "/notes")
    assert page["total"] == 25 and [n["id"] for n in page["notes"]] == list(range(25, 5, -1))
    page = api("GET", "/notes?tag=even&limit=3&offset=2")
    assert page["total"] == 13 and [n["id"] for n in page["notes"]] == [21, 19, 17]
    assert api("GET", "/notes?q=NOTE%2012")["total"] == 1
    assert [n["id"] for n in api("GET", "/notes?q=100%25")["notes"]] == [4]
    assert [n["id"] for n in api("GET", "/notes?q=A_B")["notes"]] == [5]
    assert api("GET", "/notes?q=a_b&tag=evening")["total"] == 0
    assert api("GET", "/notes?offset=99")["notes"] == []


def test_patch_and_delete(api):
    api("POST", "/notes", {"title": "Old", "body": "keep", "tags": ["a"]}, 201)
    time.sleep(1.1)
    note = api("PATCH", "/notes/1", {"title": "New"})
    assert (note["title"], note["body"], note["tags"]) == ("New", "keep", ["a"]) and note["updated"] > note["created"]
    assert api("PATCH", "/notes/1", {"tags": []})["tags"] == []
    assert api("GET", "/notes?tag=a")["total"] == 0
    api("DELETE", "/notes/1", status=204)
    for method in ("GET", "DELETE"):
        api(method, "/notes/1", status=404)
    api("PATCH", "/notes/1", {"title": "x"}, 404)


@pytest.mark.parametrize("body", ["{oops", "[]", {}, {"title": "  "}, {"title": 5}, {"title": "x" * 201}, {"title": "a", "body": 1}, {"title": "a", "tags": "b"}, {"title": "a", "tags": [1]}, {"title": "a", "color": "red"}])
def test_bad_notes(api, body):
    api("POST", "/notes", body, 400)
    assert api("GET", "/notes")["total"] == 0


def test_bad_requests(api):
    api("POST", "/notes", {"title": "x" * 200}, 201)
    for query in ("limit=0", "limit=101", "limit=x", "offset=-1", "offset=x"):
        api("GET", "/notes?" + query, status=400)
    api("PATCH", "/notes/1", {"title": ""}, 400)
    api("PATCH", "/notes/1", {"id": 7}, 400)
    for path in ("/", "/note", "/notes/abc", "/notes/1/x"):
        api("GET", path, status=404)
    api("DELETE", "/notes", status=405)
    api("PUT", "/notes/1", {"title": "a"}, 405)
    api("POST", "/notes/1", {"title": "a"}, 405)


def test_many_at_once(api):
    with concurrent.futures.ThreadPoolExecutor(16) as pool:
        made = list(pool.map(lambda i: api("POST", "/notes", {"title": f"n{i}", "tags": ["t"]}, 201)["id"], range(80)))
    assert sorted(made) == list(range(1, 81)) and api("GET", "/notes?tag=t")["total"] == 80
