#!/usr/bin/env python3
"""Compares omb with oh-my-pi (omp): python3 bench/run.py ./omb "$(which omp)" > bench/results.json

Both run in a real pseudo-terminal with an empty home folder and talk to a fake model server on this
machine, so the network and the model cost nothing. Linux only. Token counts need `tiktoken`.
"""
import fcntl, json, os, pty, re, select, shutil, signal, statistics, struct, subprocess, sys, tempfile, termios, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RUNS, WORK_RUNS = 15, 5
TOOL_CALLS = 100
STREAM_CHUNKS, STREAM_SECONDS = 1500, 15
TICK = os.sysconf("SC_CLK_TCK")
root = tempfile.mkdtemp(prefix="omb-bench-")
seen = []  # (arrival time, body) of each request that carries tools; omp also sends small ones of its own
arrived = threading.Condition()


class Model(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def do_POST(self):
        now = time.monotonic()
        raw = self.rfile.read(int(self.headers["Content-Length"]))
        body = json.loads(raw)
        # omp adds notes of its own between tool results, so look for the last prompt of ours.
        texts = [json.dumps(m["content"]) if m["role"] == "user" else "" for m in body["messages"]]
        asked = max((i for i, text in enumerate(texts) if "bench-" in text), default=0)
        said = texts[asked] or texts[-1]
        if "tools" in body and "composer-prediction" not in texts[-1]:
            with arrived:
                seen.append((now, len(raw), body))
                arrived.notify_all()
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Connection", "close")
        self.end_headers()
        done = sum(m["role"] == "tool" for m in body["messages"][asked:])
        try:
            if "tools" in body and "bench-tools" in said and done < TOOL_CALLS:
                call = json.dumps({"path": f"file{done}.txt"} | ({"i": "Reading"} if '"i"' in json.dumps(body["tools"]) else {}))
                self.send({"tool_calls": [{"index": 0, "id": f"c{done}", "type": "function", "function": {"name": "read", "arguments": call}}]})
                self.send({}, "tool_calls")
            elif "tools" in body and "bench-stream" in said:
                begun = time.monotonic()
                words = "Some **bold** words and `code` in a line that wraps now and then. ".split(" ")
                for i in range(STREAM_CHUNKS):
                    self.send({"content": "\n\n- " if i % 60 == 59 else words[i % len(words)] + " "})
                    time.sleep(max(0, begun + (i + 1) * STREAM_SECONDS / STREAM_CHUNKS - time.monotonic()))
                self.send({"content": "stream-over"})
                self.send({}, "stop")
            else:
                self.send({"content": "Done."})
                self.send({}, "stop")
            self.wfile.write(b"data: [DONE]\n\n")
        except OSError:
            pass

    def send(self, delta, finish=None):
        event = {"id": "x", "object": "chat.completion.chunk", "choices": [{"index": 0, "delta": delta, "finish_reason": finish}]}
        self.wfile.write(b"data: " + json.dumps(event).encode() + b"\n\n")
        self.wfile.flush()


class Agent:
    """One program in its own terminal, which answers the questions a real one would."""

    ANSWERS = [(b"\x1b[c", b"\x1b[?62;22c"), (b"\x1b[6n", b"\x1b[1;1R"), (b"\x1b]11;?", b"\x1b]11;rgb:0000/0000/0000\x1b\\")]

    def __init__(self, exe, home, box, cwd=f"{root}/work"):
        self.box, self.out, self.begun = box, b"", time.monotonic()
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.chdir(cwd)
            env = {"HOME": home, "PATH": os.environ["PATH"], "TERM": "xterm-256color", "COLORTERM": "truecolor", "LANG": "C.UTF-8", "TMPDIR": f"{root}/tmp", "LOCAL_API_KEY": "none"}
            os.execve(exe, [exe], env)
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", 36, 110, 0, 0))

    def read(self, seconds, until=None):
        end = time.monotonic() + seconds
        while not (until and until()):
            left = end - time.monotonic()
            if left <= 0:
                return False
            if select.select([self.fd], [], [], min(left, 0.002))[0]:
                new = os.read(self.fd, 65536)
                self.out += new
                for ask, answer in self.ANSWERS:
                    if ask in new:
                        os.write(self.fd, answer)
        return True

    def wait_for_box(self):
        if not self.read(30, lambda: self.box in self.out):
            sys.exit("the input box never appeared")
        return time.monotonic()

    def ask(self, text):
        """Types a prompt and returns its request once that reached the model, or None if it got lost."""
        count = len(seen)
        os.write(self.fd, text.encode())
        self.read(0.02)
        os.write(self.fd, b"\r")
        return seen[count] if self.read(10, lambda: len(seen) > count) else None

    def tree(self):
        kids = {}
        for line in subprocess.run(["ps", "-eo", "pid=,ppid="], capture_output=True, text=True).stdout.splitlines():
            pid, parent = map(int, line.split())
            kids.setdefault(parent, []).append(pid)
        found = [self.pid]
        for pid in found:
            found += kids.get(pid, [])
        return found

    def memory_mb(self):
        total = 0
        for pid in self.tree():
            try:
                total += int(re.search(r"^Pss:\s+(\d+)", open(f"/proc/{pid}/smaps_rollup").read(), re.M)[1])
            except OSError:
                pass
        return total * 1024 / 1e6

    def cpu_s(self):
        total = 0
        for pid in self.tree():
            try:
                total += sum(map(int, open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()[11:15]))
            except OSError:
                pass
        return total / TICK

    def close(self):
        for pid in reversed(self.tree()):
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
        os.waitpid(self.pid, 0)
        os.close(self.fd)


def homes(port):
    url = f"http://127.0.0.1:{port}/v1"
    os.makedirs(f"{root}/tmp")
    os.makedirs(f"{root}/omb/.omb")
    os.makedirs(f"{root}/omp/.omp/agent")
    os.makedirs(f"{root}/work")
    subprocess.run(["git", "init", "-q", f"{root}/work"], check=True)
    for i in range(TOOL_CALLS):
        open(f"{root}/work/file{i}.txt", "w").write(f"line {i}\n" * 40)
    model = {"id": "fake-1", "context_window": 200000, "max_tokens": 8000}
    json.dump({"model": "local/fake-1", "update": "Off", "providers": [{"name": "local", "base_url": url, "api": "Completions", "models": [model]}]}, open(f"{root}/omb/.omb/settings.json", "w"))
    open(f"{root}/omp/.omp/agent/config.yml", "w").write("setupVersion: 3\nstartup:\n  checkUpdate: false\nmodelRoles:\n  default: local/fake-1\n")
    open(f"{root}/omp/.omp/agent/models.yml", "w").write(
        f"providers:\n  local:\n    baseUrl: {url}\n    api: openai-completions\n    apiKey: LOCAL_API_KEY\n"
        "    models:\n      - id: fake-1\n        name: Fake 1\n        contextWindow: 200000\n        maxTokens: 8000\n")


def tokens(body):
    """What each new session costs before the user has said anything: instructions and tools."""
    try:
        import tiktoken
    except ImportError:
        return None
    text = json.dumps(body["tools"]) + "".join(json.dumps(m["content"], ensure_ascii=False) for m in body["messages"])
    return len(tiktoken.get_encoding("o200k_base").encode(text, disallowed_special=()))


def main():
    omb, omp = map(os.path.realpath, sys.argv[1:3])
    server = ThreadingHTTPServer(("127.0.0.1", 0), Model)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    homes(server.server_port)
    agents = {"omb": (omb, f"{root}/omb", "›".encode()), "omp": (omp, f"{root}/omp", "╰─".encode())}
    rows = {name: {"paint_ms": [], "prompt_ms": [], "memory_mb": [], "idle_cpu_percent": []} for name in agents}
    result = {name: {} for name in agents}

    for run in range(WORK_RUNS):
        for name, args in agents.items():
            a = Agent(*args)
            a.wait_for_box()
            a.read(3)
            count = len(seen)
            a.ask("bench-tools")
            if not a.read(120, lambda: len(seen) > count + TOOL_CALLS):
                sys.exit(f"{name} made only {len(seen) - count - 1} tool calls")
            times = [t for t, *_ in seen[count:]]
            a.read(3)
            cpu, mark, begun = a.cpu_s(), len(a.out), time.monotonic()
            a.ask("bench-stream")
            if not a.read(STREAM_SECONDS + 30, lambda: b"stream-over" in a.out[mark:]):
                sys.exit(f"{name} never showed the end of the stream")
            work = {
                "tool_step_ms": statistics.median(b - a for a, b in zip(times, times[1:])) * 1000,
                "stream_cpu_percent": (a.cpu_s() - cpu) / (time.monotonic() - begun) * 100,
                "memory_after_mb": a.memory_mb(),
            }
            a.close()
            for key, value in work.items():
                rows[name].setdefault(key, []).append(value)
            print(f"work {run + 1}/{WORK_RUNS} {name}", {k: round(v, 1) for k, v in work.items()}, file=sys.stderr)

    for run in range(-2, RUNS):  # The first two warm up caches, and omp unpacks its libraries.
        for name, args in agents.items():
            # omp now and then drops an Enter typed right as its box appears. Such a round is repeated.
            while True:
                a = Agent(*args)
                painted = a.wait_for_box()
                request = a.ask("hi")
                if request:
                    break
                a.close()
            at, size, body = request
            if run >= 0:
                rows[name]["paint_ms"].append((painted - a.begun) * 1000)
                rows[name]["prompt_ms"].append((at - a.begun) * 1000)
            a.close()
            result[name].update(request_kb=size / 1000, request_tokens=tokens(body), tools=len(body["tools"]))
        print(f"start {run + 1}/{RUNS}", file=sys.stderr)

    for run in range(3):
        for name, args in agents.items():
            a = Agent(*args)
            a.wait_for_box()
            a.read(8)
            rows[name]["memory_mb"].append(a.memory_mb())
            cpu = a.cpu_s()
            a.read(20)
            rows[name]["idle_cpu_percent"].append((a.cpu_s() - cpu) / 20 * 100)
            a.close()
        print(f"idle {run + 1}/3", file=sys.stderr)

    for name, (exe, *_) in agents.items():
        for key, values in rows[name].items():
            result[name][key] = statistics.median(values)
        result[name]["program_mb"] = os.path.getsize(exe) / 1e6
        version = subprocess.run([exe, "--version"], capture_output=True, text=True, env={"HOME": f"{root}/{name}"}).stdout
        result[name]["version"] = re.search(r"\d+\.\d+\.\d+", version)[0]
        result[name] = {k: round(v, 2) if isinstance(v, float) else v for k, v in sorted(result[name].items())}
    result["runs"] = RUNS
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    try:
        main()
    finally:
        shutil.rmtree(root, ignore_errors=True)
