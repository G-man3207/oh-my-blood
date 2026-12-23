#!/usr/bin/env python3
"""Has omb and oh-my-pi (omp) do the same real work with the same real model:

    MODEL_URL=https://.../v1 MODEL_KEY=... MODEL=deepseek-v4.1-flash PRICES=0.30,0.01,1.10 \
        python3 bench/tasks.py ./omb "$(which omp)" [runs] [task ...] > bench/tasks.json

This costs money. PRICES is dollars per million new input, cached input and output tokens. Each agent
runs in its own terminal with default settings, an empty home folder and a fresh copy of the task. A
recorder between it and the model counts the tokens the provider reports, and `check.py`, which the
agent never sees, decides whether the work is right. Needs `pytest`, `pyyaml`, git and Linux.
"""
import concurrent.futures, http.client, json, os, random, re, shutil, statistics, subprocess, sys, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from run import Agent, root

HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT = "Do what TASK.md says. Work on your own and don't ask questions."
TIMEOUT, QUIET, AT_ONCE = 1200, 15, 4
TINYDB = ("https://github.com/msiemens/tinydb", "10644a0e07ad180c5b756aba272ee6b0dbd12df8")  # v4.8.2
UPSTREAM = urllib.parse.urlsplit(os.environ["MODEL_URL"])
MODEL, EFFORT = os.environ["MODEL"], os.environ.get("EFFORT", "high")
PRICES = [float(p) / 1e6 for p in os.environ["PRICES"].split(",")]
# omp also asks the model to name the session and to guess the next prompt. That costs tokens, but the
# user doesn't wait for it.
ASIDE = re.compile("<(title-request|composer-prediction)>")
logs = {}  # run id -> what went over the wire


class Recorder(BaseHTTPRequestHandler):
    """Passes each request on with the real key, and notes what the provider says it cost."""

    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def do_POST(self):
        _, run, path = self.path.split("/", 2)
        log = logs[run]
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        body["stream_options"] = {"include_usage": True}
        note = {"begun": time.monotonic(), "aside": not body.get("tools") or bool(ASIDE.search(json.dumps(body["messages"][-1]))), "effort": body.get("reasoning_effort"), "model": body["model"], "calls": 0, "usage": {}}
        log["open"] += 1
        try:
            server = http.client.HTTPSConnection(UPSTREAM.netloc, timeout=600)
            server.request("POST", f"{UPSTREAM.path}/{path.removeprefix('v1/')}", json.dumps(body), {"Content-Type": "application/json", "Authorization": f"Bearer {os.environ['MODEL_KEY']}"})
            answer = server.getresponse()
            note["status"] = answer.status
            self.send_response(answer.status)
            self.send_header("Content-Type", answer.getheader("Content-Type", "text/event-stream"))
            self.send_header("Connection", "close")
            self.end_headers()
            for line in answer:
                self.wfile.write(line)
                self.wfile.flush()
                if line.startswith(b"data: {"):
                    event = json.loads(line[6:])
                    note["usage"] = event.get("usage") or note["usage"]
                    for choice in event.get("choices", []):
                        note["calls"] += sum(1 for c in choice.get("delta", {}).get("tool_calls") or [] if c.get("id"))
        except OSError as e:
            note["error"] = str(e)
        finally:
            note["ended"] = time.monotonic()
            log["requests"].append(note)
            log["open"] -= 1


def rates(folder):
    """A 2,400-line file of prices, and a copy with the numbers behind it for `check.py`."""
    pick = random.Random(7)
    countries = "Austria Belgium Brazil Bulgaria Canada Chile China Croatia Cyprus Czechia Denmark Estonia Finland France Germany Greece Hungary Iceland India Ireland Israel Italy Japan Kenya Latvia Lithuania Luxembourg Malta Mexico Morocco Netherlands Norway Peru Poland Portugal Romania Serbia Slovakia Slovenia Spain Sweden Switzerland Thailand Tunisia Turkey Ukraine Uruguay Vietnam".split()
    codes = "at be br bg ca cl cn hr cy cz dk ee fi fr de gr hu is in ie il it jp ke lv lt lu mt mx ma nl no pe pl pt ro rs sk si es se ch th tn tr ua uy vn".split()
    fixed = {("no", "economy"): {"base": 6.90, "free": 90}, ("ch", "express"): {"step": 1.95, "from": 5}, ("jp", "standard"): {"max": None}, ("br", "express"): {"remote": 11.50}}
    text = '"""Shipping prices per country and service."""\nimport math\n\n\nclass TooHeavy(Exception):\n    pass\n'
    specs = {}
    for country, code in zip(countries, codes):
        for service in ("economy", "standard", "express", "pickup"):
            s = {"base": pick.randrange(390, 2990, 10) / 100, "step": pick.randrange(45, 395, 5) / 100, "from": pick.choice([1, 2, 5]), "free": pick.choice([None, 50, 90, 150]), "max": pick.choice([None, 20, 30]), "remote": pick.randrange(200, 1500, 50) / 100}
            s |= fixed.get((code, service), {})
            specs[f"rate_{code}_{service}"] = s
            text += f'\n\ndef rate_{code}_{service}(kg, order, remote=False):\n    """{country}, {service}."""\n'
            if s["max"]:
                text += f"    if kg > {s['max']}:\n        raise TooHeavy({s['max']})\n"
            if s["free"]:
                text += f"    if order >= {s['free']}:\n        return 0.0\n"
            text += f"    price = {s['base']:.2f}\n    if kg > {s['from']}:\n        price += math.ceil(kg - {s['from']}) * {s['step']:.2f}\n"
            text += f"    if remote:\n        price += {s['remote']:.2f}\n    return round(price, 2)\n"
    open(f"{folder}/rates.py", "w").write(text)
    return text + f"\nSPECS = {specs!r}\n"


def tinydb(folder):
    shutil.copytree(f"{root}/tinydb", folder, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git", ".github", "artwork"))
    open(f"{folder}/pytest.ini", "w").write("[pytest]\n")  # The original needs a coverage plugin.


def buggy_tinydb(folder):
    tinydb(folder)
    path = f"{folder}/tinydb/queries.py"
    text = open(path).read()
    broken = text.replace("hashval = ('or', frozenset(", "hashval = ('and', frozenset(")
    assert broken != text
    open(path, "w").write(broken)
    return broken


SETUPS = {"build-cli": None, "build-api": None, "fix-bug": buggy_tinydb, "add-feature": tinydb, "rename": tinydb, "large-file": rates}


def prepare(task, folder):
    """A fresh copy of the task. Returns what `check.py` gets to see besides the result."""
    os.makedirs(folder)
    broken = SETUPS[task](folder) if SETUPS[task] else None
    shutil.copy(f"{HERE}/tasks/{task}/TASK.md", folder)
    git = ["git", "-C", folder, "-c", "user.name=bench", "-c", "user.email=bench@localhost"]
    subprocess.run([*git, "init", "-q", "-b", "main"], check=True)
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "start"], check=True)
    if broken:
        open(f"{folder}.broken.py", "w").write(broken)


def grade(task, folder):
    env = {**os.environ, "WORK": folder, "BROKEN": f"{folder}.broken.py", "PYTHONDONTWRITEBYTECODE": "1"}
    env.pop("MODEL_KEY")
    shutil.copy(f"{HERE}/tasks/{task}/check.py", f"{folder}_check.py")
    checks = [["-c", "/dev/null", "--rootdir", root, f"{folder}_check.py"]]
    if SETUPS[task] in (tinydb, buggy_tinydb):
        checks.append(["-c", "/dev/null", "--rootdir", folder, f"{folder}/tests"])
    text = ""
    for args in checks:
        p = subprocess.run([sys.executable, "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider", *args], cwd=folder, env=env, capture_output=True, text=True, timeout=300)
        if p.returncode:
            text += p.stdout[-3000:] + p.stderr[-500:]
    return text


def write_home(name, home, url):
    if name == "omb":
        model = {"id": MODEL, "context_window": 200000, "max_tokens": 32000, "efforts": ["Low", "High"]}
        os.makedirs(f"{home}/.omb")
        json.dump({"model": f"local/{MODEL}", "effort": EFFORT.capitalize(), "update": "Off", "providers": [{"name": "local", "base_url": url, "api": "Completions", "models": [model]}]}, open(f"{home}/.omb/settings.json", "w"))
    else:
        os.makedirs(f"{home}/.omp/agent")
        open(f"{home}/.omp/agent/config.yml", "w").write(f"setupVersion: 3\nstartup:\n  checkUpdate: false\nmodelRoles:\n  default: local/{MODEL}\ndefaultThinkingLevel: {EFFORT}\n")
        open(f"{home}/.omp/agent/models.yml", "w").write(
            f"providers:\n  local:\n    baseUrl: {url}\n    api: openai-completions\n    apiKey: LOCAL_API_KEY\n    compat:\n      supportsDeveloperRole: false\n      supportsReasoningEffort: true\n"
            f"    models:\n      - id: {MODEL}\n        name: Model\n        reasoning: true\n        contextWindow: 200000\n        maxTokens: 32000\n        thinking:\n          mode: effort\n          efforts: [low, high]\n")
        if os.path.isdir(f"{root}/natives"):
            os.symlink(f"{root}/natives", f"{home}/.omp/natives")


def do(name, exe, box, task, number, port):
    run = f"{task}-{number}-{name}"
    folder, home = f"{root}/{run}/{task}", f"{root}/{run}/home"
    prepare(task, folder)
    write_home(name, home, f"http://127.0.0.1:{port}/{run}/v1")
    log = logs[run] = {"open": 0, "requests": []}
    main = lambda: [r for r in log["requests"] if not r["aside"]]
    agent = Agent(exe, home, box, folder)
    try:
        agent.wait_for_box()
        agent.read(2)
        os.write(agent.fd, PROMPT.encode())
        agent.read(0.3)
        begun = time.monotonic()
        for _ in range(3):  # omp now and then drops the first Enter.
            os.write(agent.fd, b"\r")
            if agent.read(10, lambda: log["open"] or log["requests"]):
                break
        over = lambda: not log["open"] and main() and not main()[-1]["calls"] and time.monotonic() - log["requests"][-1]["ended"] > QUIET
        finished = agent.read(TIMEOUT, over)
    finally:
        agent.close()
    failure = grade(task, folder)
    uses = [r["usage"] for r in log["requests"]]
    total = sum(u.get("prompt_tokens", 0) for u in uses)
    cached = sum((u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0 for u in uses)
    output = sum(u.get("completion_tokens", 0) for u in uses)
    row = {
        "task": task, "agent": name, "passed": not failure and finished, "failed": sorted(set(re.findall(r"^(?:FAILED|ERROR) \S*?(?:::(\S+))", failure, re.M))) if finished else ["timeout"],
        "seconds": round(max(r["ended"] for r in main()) - begun, 1),
        "requests": len(main()), "side_requests": len(uses) - len(main()), "tool_calls": sum(r["calls"] for r in log["requests"]),
        "input": total, "cached": cached, "output": output, "largest_input": max(u.get("prompt_tokens", 0) for u in uses),
        "dollars": round((total - cached) * PRICES[0] + cached * PRICES[1] + output * PRICES[2], 5),
    }
    odd = [r for r in log["requests"] if r.get("status") != 200 or not r["usage"] or r.get("error")]
    print(json.dumps(row), f"efforts={sorted({str(r['effort']) for r in log['requests']})}", f"odd={[(r.get('status'), r.get('error')) for r in odd]}" if odd else "", file=sys.stderr, flush=True)
    if os.environ.get("KEEP"):
        out = f"{os.environ['KEEP']}/{run}"
        shutil.copytree(folder, out, dirs_exist_ok=True)
        open(f"{out}.failure.txt", "w").write(failure)
        open(f"{out}.screen.txt", "wb").write(agent.out)
    shutil.rmtree(f"{root}/{run}", ignore_errors=True)
    return row


def main():
    exes = dict(zip(("omb", "omp"), map(os.path.realpath, sys.argv[1:3])))
    runs, tasks = int((sys.argv[3:] or [5])[0]), sys.argv[4:] or list(SETUPS)
    os.environ["PATH"] = os.path.dirname(sys.executable) + ":" + os.environ["PATH"]
    os.makedirs(f"{root}/tmp")
    subprocess.run(["git", "init", "-q", f"{root}/tinydb"], check=True)
    subprocess.run(["git", "-C", f"{root}/tinydb", "fetch", "-q", "--depth", "1", *TINYDB], check=True)
    subprocess.run(["git", "-C", f"{root}/tinydb", "checkout", "-q", "FETCH_HEAD"], check=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), Recorder)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    boxes = {"omb": "›".encode(), "omp": "╰─".encode()}
    # omp unpacks its libraries on the first start; every later home links to them.
    write_home("omp", f"{root}/first", "http://127.0.0.1:9/v1")
    first = Agent(exes["omp"], f"{root}/first", boxes["omp"], f"{root}/tmp")
    first.wait_for_box()
    first.read(5)
    first.close()
    if os.path.isdir(f"{root}/first/.omp/natives"):
        os.rename(f"{root}/first/.omp/natives", f"{root}/natives")
    with concurrent.futures.ThreadPoolExecutor(AT_ONCE) as pool:
        jobs = [pool.submit(do, name, exes[name], boxes[name], task, n, server.server_port) for n in range(runs) for task in tasks for name in exes]
        rows = [j.result() for j in jobs]
    versions = {n: re.search(r"\d+\.\d+\.\d+", subprocess.run([e, "--version"], capture_output=True, text=True).stdout)[0] for n, e in exes.items()}
    head = json.dumps({"model": MODEL, "effort": EFFORT, "runs": runs, "versions": versions})
    print(head[:-1] + ', "rows": [\n' + ",\n".join(map(json.dumps, rows)) + "\n]}")


if __name__ == "__main__":
    try:
        main()
    finally:
        subprocess.run(["pkill", "-f", root])  # Servers that an agent started and forgot.
        shutil.rmtree(root, ignore_errors=True)
