"""Run one heavy command without freezing the computer: python calm.py [--max 600] -- command arguments...
Put it before every Blender, solver or image script that lasts over a few seconds, in sub-agents too. Solvers and renders started in parallel once froze a 6-core laptop and closed the person's programs.
- one heavy command at a time on the whole computer: the others wait for their turn, across agents and sessions, first come first served
- on Windows a bare `bash` may open WSL: give "C:/Program Files/Git/bin/bash.exe", or write the round as a Python script
- low priority and half of the processor, children included: the person keeps a usable computer
- waits up to 5 minutes while the processor is over 70 % or free memory is under 4 GB, stops with code 3 if memory stays short
- after --max seconds (600 by default) stops the command and everything it started, code 124
- a script started through calm.py keeps the turn for all its steps: a calm.py inside it runs at once instead of waiting. Put build, render and compare in ONE script, or in one line with --then between commands (stops at the first failure): ten steps queued one by one waited ten times behind other sessions
Do not start pools with more workers than half the cores. Self-test: python calm.py"""
import ctypes, os, subprocess, sys, tempfile, time
WIN = os.name == "nt"; LOCK = os.path.join(tempfile.gettempdir(), "calm-heavy.lock")

def load(pause=1.5):
    """Share of the processor in use, 0 to 1."""
    if not WIN: return min(1., os.getloadavg()[0] / os.cpu_count())
    def t(): a = [ctypes.c_ulonglong() for _ in range(3)]; ctypes.windll.kernel32.GetSystemTimes(*map(ctypes.byref, a)); return a[0].value, a[1].value + a[2].value
    i, n = t(); time.sleep(pause); j, m = t(); return 1 - (j - i) / max(1, m - n)
def free_gb():
    if not WIN: return os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2**30 if "SC_AVPHYS_PAGES" in os.sysconf_names else 99.
    class M(ctypes.Structure): _fields_ = [("size", ctypes.c_ulong), ("used", ctypes.c_ulong)] + [(f"v{k}", ctypes.c_ulonglong) for k in range(7)]
    m = M(); m.size = ctypes.sizeof(m); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.v1 / 2**30
def hold(f):
    """Take the turn, or say no. The system frees it if this program dies."""
    try:
        if WIN: import msvcrt; f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else: import fcntl; fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError: return False
def ticket():
    """First come, first served: a file per waiting command, locked by its owner. Returns the file and a function that counts the ones before it."""
    d = LOCK + ".queue"; os.makedirs(d, exist_ok=True); name = f"{time.time_ns():020d}-{os.getpid()}"; mine = open(os.path.join(d, name), "a+b"); hold(mine)
    def before():
        n = 0
        for f in sorted(os.listdir(d)):
            if f >= name: break
            try:
                with open(os.path.join(d, f), "a+b") as g: dead = hold(g)
                if dead: os.remove(os.path.join(d, f))      # its owner is gone
                else: n += 1
            except OSError: n += 1
        return n
    return mine, before
def quiet():
    half = max(1, os.cpu_count() // 2)
    if WIN: k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = ctypes.c_void_p; me = ctypes.c_void_p(k.GetCurrentProcess()); k.SetPriorityClass(me, 0x4000); k.SetProcessAffinityMask(me, ctypes.c_size_t((1 << half) - 1))
    else: os.nice(10); hasattr(os, "sched_setaffinity") and os.sched_setaffinity(0, set(sorted(os.sched_getaffinity(0))[:half]))
    for n in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ.setdefault(n, str(min(4, half)))

def one(cmd, left, longest):
    p = subprocess.Popen(cmd, start_new_session=not WIN)
    try: return p.wait(left)
    except BaseException as e:
        if WIN: subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        else: import signal; os.killpg(p.pid, signal.SIGKILL)
        p.wait()
        if isinstance(e, subprocess.TimeoutExpired): print(f"calm: stopped after {longest} s"); return 124
        raise
def steps(cmd, longest):
    """The commands between --then, one after the other, until one fails."""
    end = time.time() + longest; todo = [[]]
    for w in cmd: todo.append([]) if w == "--then" else todo[-1].append(w)
    for c in todo:
        code = one(c, max(1, end - time.time()), longest)
        if code: return code
    return 0

def run(cmd, longest=600, wait=300):
    if os.environ.get("CALM_TURN"): return steps(cmd, longest)      # already inside a turn: waiting for it would last forever
    f = open(LOCK, "a+b"); mine, before = ticket(); told, start = -1, time.time()
    while (n := before()) or not hold(f):
        if n != told: print(f"calm: waiting, {n + 1} before this one, since {time.time() - start:.0f} s", flush=True); told = n
        time.sleep(1)
    mine.close()
    try: os.remove(mine.name)
    except OSError: pass
    try:
        end = time.time() + wait
        while time.time() < end and (load() > .7 or free_gb() < 4): time.sleep(3)
        if free_gb() < 2: print("calm: under 2 GB of free memory, not started"); return 3
        quiet(); os.environ["CALM_TURN"] = "1"; return steps(cmd, longest)
    finally: f.close()

def test():
    py = sys.executable; me = os.path.abspath(__file__); go = lambda *a, **k: subprocess.Popen([py, me, *a], stdout=subprocess.PIPE, text=True, **k)
    a = go("--", py, "-c", "import time;print('S',time.time(),flush=True);time.sleep(2);print('E',time.time())"); time.sleep(.3); b = go("--", py, "-c", "import time;print('S',time.time())"); x, y = a.communicate()[0], b.communicate()[0]
    s = lambda t, k: float(next(l for l in t.splitlines() if l.startswith(k)).split()[1]); assert not s(x, "S") < s(y, "S") < s(x, "E"), "two heavy commands ran together"
    c = go("--max", "2", "--", py, "-c", "import subprocess,sys;subprocess.run([sys.executable,'-c','import time;time.sleep(60)'])"); t = time.time(); c.communicate(); assert c.returncode == 124
    n = go("--", py, "-c", "import os,sys;print(os.process_cpu_count() if hasattr(os,'process_cpu_count') else 0);sys.exit(7)"); n.communicate(); assert n.returncode == 7
    m = go("--max", "30", "--", py, me, "--", py, "-c", "print('in')", "--then", py, me, "--", py, "-c", "print('two')"); assert m.communicate()[0].split() == ["in", "two"] and m.returncode == 0; m = go("--", py, "-c", "import sys;sys.exit(5)", "--then", py, "-c", "print('no')"); assert m.communicate()[0] == "" and m.returncode == 5; print("calm.py OK")

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: test(); sys.exit()
    if "--" not in a: sys.exit(__doc__)
    i = a.index("--"); sys.exit(run(a[i + 1:], float(a[a.index("--max") + 1]) if "--max" in a[:i] else 600))
