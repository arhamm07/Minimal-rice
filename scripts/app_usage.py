"""Stream per-application CPU and resident memory while the popup is open."""
import json
import os
import signal
import time

PAGE = os.sysconf("SC_PAGE_SIZE")
PROC = "/proc"


def read_process(folder):
    # comm may contain spaces and closing parentheses. Fields start at state (3).
    path = os.fspath(folder)
    with open(path + "/stat", "rb") as stat:
        name, _, rest = stat.read().rpartition(b") ")
    fields = rest.split()
    comm = name.partition(b"(")[2].decode(errors="replace")
    ticks = int(fields[11]) + int(fields[12])
    start = int(fields[19])
    rss = int(fields[21]) * PAGE
    try:
        executable = os.path.basename(os.readlink(path + "/exe")).removesuffix(" (deleted)")
    except OSError:
        executable = comm
    if executable.startswith(("python", "node", "java", "bash", "ruby")):
        executable = comm
    return (folder.name, start), (executable or comm, ticks, rss)


def snapshot():
    with open(os.path.join(PROC, "stat"), "rb") as stat:
        total = sum(map(int, stat.readline().split()[1:9]))
    processes = {}
    uid, own_pid = os.getuid(), str(os.getpid())
    with os.scandir(PROC) as folders:
        for folder in folders:
            if not folder.name.isdecimal() or folder.name == own_pid:
                continue
            try:
                if folder.stat().st_uid != uid:
                    continue
                key, record = read_process(folder)
                processes[key] = record
            except (OSError, IndexError, ValueError):
                continue  # Process ended or access was restricted.
    return total, processes


def aggregate(current, previous):
    total, records = current
    prior, old = previous or (total, {})
    elapsed = total - prior
    apps = {}
    for key, (name, ticks, rss) in records.items():
        app = apps.setdefault(name, {"name": name, "cpu": 0 if elapsed > 0 else -1,
                                     "ram": 0, "count": 0})
        app["count"] += 1
        app["ram"] += rss
        if elapsed > 0 and key in old and old[key][0] == name:
            app["cpu"] += 100 * max(0, ticks - old[key][1]) / elapsed
    return list(apps.values())


if __name__ == "__main__":
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    previous = None
    while True:
        sample = snapshot()
        print(json.dumps(aggregate(sample, previous)), flush=True)
        time.sleep(1 if previous else 0.5)
        previous = sample
