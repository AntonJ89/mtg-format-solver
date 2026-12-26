"""Pool of long-lived Forge workers (runner/src/mtgsim/TuneRunner.java) with an on-disk result cache.

A game is (deck A slots, opponent file, seed, who is on the play). Results are cached by the content of both decks,
of forge.jar and of the card scripts, so an interrupted run resumes where it stopped, and an engine update never reuses old games.
"""
import hashlib, json, os, queue, subprocess, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JAR = os.path.join(ROOT, "forge.jar")
CLASSES = os.path.join(ROOT, "runner", "classes")
RUNDIR = os.path.join(ROOT, "run")


def sha(data):
    return hashlib.sha256(data).hexdigest()[:16]


def read_dck(path):
    """-> (main slots, side slots): one entry per physical card."""
    main, side, sec = [], [], None
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line.startswith("["):
            sec = line.lower()
        elif line and sec in ("[main]", "[sideboard]"):
            n, name = line.split(" ", 1)
            (main if sec == "[main]" else side).extend([name.split("|")[0]] * int(n))
    return main, side


def dck_text(name, main, side):
    def block(cards):
        order = dict.fromkeys(cards)
        return "\n".join(f"{cards.count(c)} {c}" for c in order)
    return f"[metadata]\nName={name}\n[Main]\n{block(main)}\n[Sideboard]\n{block(side)}\n"


class Engine:
    def __init__(self, workdir, workers, timeout=120, heap="2g", scripts=""):
        """scripts: digest of the card scripts and AI profiles, which are not part of the jar"""
        self.workdir, self.n, self.timeout, self.heap = os.path.abspath(workdir), workers, timeout, heap
        os.makedirs(os.path.join(self.workdir, "decks"), exist_ok=True)
        h = hashlib.sha256()
        with open(JAR, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        h.update(scripts.encode())
        self.build = h.hexdigest()[:16]
        self.cache_path = os.path.join(self.workdir, "games.jsonl")
        self.cache = {}
        if os.path.exists(self.cache_path):
            for line in open(self.cache_path):
                try:
                    r = json.loads(line)
                except ValueError:
                    continue  # line cut off by an interrupted run
                self.cache[r["key"]] = r
        self.procs, self.opp_hash, self.played, self.play_ms = [], {}, 0, 0
        self.lock = threading.Lock()

    def key(self, main, side, opp, seed, play):
        if opp not in self.opp_hash:
            self.opp_hash[opp] = sha(open(opp, "rb").read())
        return sha("\n".join([self.build, *main, "--", *sorted(side), self.opp_hash[opp], str(seed), str(int(play))]).encode())

    def _files(self, main, side):
        h = sha("\n".join([*main, "--", *side]).encode())
        dck, slots = (os.path.join(self.workdir, "decks", h + ext) for ext in (".dck", ".slots"))
        with self.lock:  # several workers may want the same new deck at once
            if not os.path.exists(slots):
                for path, text in ((dck, dck_text(h, main, side)), (slots, "\n".join(main) + "\n")):
                    with open(path + ".tmp", "w", encoding="utf-8") as f:
                        f.write(text)
                    os.replace(path + ".tmp", path)
        return dck, slots

    def _start(self, i):
        log = open(os.path.join(self.workdir, f"worker{i}.log"), "a")
        p = subprocess.Popen(["java", f"-Xmx{self.heap}", "-XX:+DisableExplicitGC", "-Djava.awt.headless=true",
                              "-cp", f"{CLASSES}:{JAR}", "mtgsim.TuneRunner"],
                             cwd=RUNDIR, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log, text=True, bufsize=1)
        for line in p.stdout:
            if line.startswith("READY"):
                return p
        raise RuntimeError(f"worker {i} did not start, see {self.workdir}/worker{i}.log")

    def play(self, jobs, label=""):
        """jobs: list of (main, side, opp_path, seed, a_on_play). Returns results in the same order."""
        keys = [self.key(*j) for j in jobs]
        todo = queue.Queue()
        queued = set()
        for k, j in zip(keys, jobs):
            if k not in self.cache and k not in queued:
                queued.add(k)
                todo.put((k, j))
        total, done, t0, failures = len(queued), [0], time.time(), []
        if total:
            with open(self.cache_path, "a") as out:
                def loop(i):
                    try:
                        while True:
                            try:
                                k, (main, side, opp, seed, play) = todo.get_nowait()
                            except queue.Empty:
                                return
                            if len(self.procs) <= i or self.procs[i].poll() is not None:
                                p = self._start(i)
                                with self.lock:
                                    while len(self.procs) <= i:
                                        self.procs.append(p)
                                    self.procs[i] = p
                            p = self.procs[i]
                            dck, slots = self._files(main, side)
                            r = None
                            try:
                                p.stdin.write("\t".join(["0", dck, slots, os.path.abspath(opp), str(seed), str(int(play)), str(self.timeout)]) + "\n")
                                p.stdin.flush()
                                for line in p.stdout:
                                    if line.startswith("RESULT\t"):
                                        r = json.loads(line[7:])
                                        break
                            except (BrokenPipeError, OSError):
                                pass
                            if r is None:  # the JVM died; the next loop starts a new one
                                p.kill(); p.wait()
                                r = dict(winner="draw", turns=-1, ms=0, status="error", seen=[], error="worker died")
                            with self.lock:
                                r["key"] = k
                                r.pop("id", None)
                                self.cache[k] = r
                                if r["status"] != "error":  # errors are retried on the next run
                                    out.write(json.dumps(r) + "\n"); out.flush()
                                self.played += 1; self.play_ms += r["ms"]; done[0] += 1
                                if done[0] % 100 == 0 or done[0] == total:
                                    print(f"  {label}: {done[0]}/{total} games, {done[0] / (time.time() - t0) * 3600:.0f}/h",
                                          file=sys.stderr, flush=True)
                    except Exception as e:
                        failures.append(e)
                # Start workers one after another so self.procs fills in order.
                while len(self.procs) < min(self.n, total):
                    self.procs.append(self._start(len(self.procs)))
                threads = [threading.Thread(target=loop, args=(i,)) for i in range(min(self.n, total))]
                for t in threads: t.start()
                for t in threads: t.join()
            if failures:
                raise failures[0]
            errors = [self.cache[k]["error"] for k in queued if self.cache[k]["status"] == "error"]
            if len(errors) > max(3, 0.05 * total):
                raise RuntimeError(f"{len(errors)} of {total} games failed, e.g. {errors[0]}; see worker logs in {self.workdir}")
        return [self.cache[k] for k in keys]

    def close(self):
        for p in self.procs:
            try:
                p.stdin.close(); p.wait(timeout=20)
            except Exception:
                p.kill()
        self.procs = []
