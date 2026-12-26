"""Plays the games of simulate.py and simulate_bo3.py in one shared, warmed-up Forge process.

A fresh JVM needs about 7 s to load Forge, and its first games are several times slower than later ones, so a process
per worker and matchup spends much of its time warming up. Here one process plays everything, with one game per
thread (runner/src/mtgsim/SimServer.java).

    with forge_server.start(threads=4, log="server.log") as server:
        error = server.run("MatchRunner", [args...], trace_dir)      # None if it went well; call it from any thread

A script that runs simulate.py or simulate_bo3.py many times starts a server and gives them server.env(): they then
use it instead of starting their own.
"""
import contextlib, os, queue, shutil, socket, subprocess, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
JAR = os.path.join(HERE, "forge.jar")
CLASSES = os.path.join(HERE, "runner", "classes")
RUNDIR = os.path.join(HERE, "run")  # must contain the res/ symlink to forge-gui/res
ENV = "MTGSIM_SERVER"


def java_command(threads):
    """The java command line up to the main class, for a process that plays this many games at a time."""
    return ["java", f"-Xmx{2 + threads}g", "-XX:+UseParallelGC",
            "-XX:+DisableExplicitGC",  # Forge asks for a full collection after every game, which would stop the other games
            "-XX:-DontCompileHugeMethods",  # or the JVM only ever interprets some busy methods, such as cardHasProperty
            "-Djava.awt.headless=true", "-cp", f"{CLASSES}:{JAR}"]


def monte_carlo(mc):
    """Whether any deck is played by a rollout AI: --mc on, or the per-deck setting MTGSIM_AI_A / MTGSIM_AI_B."""
    return mc == "on" or any(os.environ.get(v, "off") not in ("", "off") for v in ("MTGSIM_AI_A", "MTGSIM_AI_B"))


class Server:
    def __init__(self, paths, one_job_each):
        self.paths = paths
        self.free = None
        if one_job_each:
            self.free = queue.Queue()
            for p in paths:
                self.free.put(p)

    def env(self):
        """Environment for a child script that should use this server."""
        assert self.free is None, "separate processes cannot be shared with another script"
        return {**os.environ, ENV: self.paths[0]}

    def run(self, runner, args, trace_dir=None):
        """Plays one job and waits for it. -> None or an error message"""
        fields = [runner, trace_dir or "", *map(str, args)]
        if any(c in f for f in fields for c in "\t\n"):
            return "tabs and line breaks are not allowed in file names"
        path = self.free.get() if self.free else self.paths[0]
        try:
            with socket.socket(socket.AF_UNIX) as s:
                s.connect(path)
                s.sendall(("\t".join(fields) + "\n").encode())
                answer = s.makefile(encoding="utf-8").readline().strip()
        except OSError as e:
            return f"no connection to the Forge process: {e}"
        finally:
            if self.free:
                self.free.put(path)
        return None if answer == "OK" else answer or "the Forge process died"


@contextlib.contextmanager
def start(threads, log, separate=False):
    """The server named in the environment, or a new one for the length of the block, with its output in the file `log`.

    separate=True starts a process per thread instead. The Monte Carlo AI needs that: it keeps the time limit of its
    rollouts in a static field, so two of its games in one process would cut each other short.
    """
    if os.environ.get(ENV) and not separate:
        yield Server([os.environ[ENV]], False)
        return
    tmp = tempfile.mkdtemp(prefix="mtgsim")  # not next to the results: a socket path can only have about 100 characters
    paths, procs = [], []
    try:
        with open(log, "w") as f:
            for i in range(threads if separate else 1):
                per = 1 if separate else threads
                paths.append(os.path.join(tmp, f"socket{i}"))
                procs.append(subprocess.Popen(java_command(per) + ["mtgsim.SimServer", paths[-1], str(per)],
                                              cwd=RUNDIR, stdin=subprocess.PIPE, stdout=f, stderr=subprocess.STDOUT))
                while not os.path.exists(paths[-1]):  # one after another: on a fresh machine they would collide creating ~/.forge
                    if procs[-1].poll() is not None:
                        raise RuntimeError(f"Forge did not start, see {log}")
                    time.sleep(0.05)
        yield Server(paths, separate)
    finally:
        for p in procs:
            p.stdin.close()  # tells it to stop
        for p in procs:
            try:
                p.wait(timeout=20)
            except subprocess.TimeoutExpired:
                p.kill()
        shutil.rmtree(tmp, ignore_errors=True)
