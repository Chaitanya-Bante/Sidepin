"""One directory watch and a bounded binary JSONL tail."""

from datetime import datetime, timedelta
import sys
import ctypes, os, select, stat, struct, time
from .reducer import Reducer

MAX = 1024 * 1024


def validate(path):
    s = path.lstat()
    if (
        path.suffix != ".jsonl"
        or not stat.S_ISREG(s.st_mode)
        or (os.name != "nt" and s.st_uid != os.getuid())
    ):
        raise ValueError("Select an owned regular .jsonl file (no symlinks)")
    return s


class Reader:
    def __init__(self, path, demo=False):
        self.path = path
        self.demo = demo
        self.shift = None
        self.reset()

    def reset(self):
        self.identity = None
        self.offset = 0
        self.anchor = b""
        self.skipping = False
        self.reducer = Reducer()

    def snapshot(self):
        try:
            initial = validate(self.path)
            with os.fdopen(
                os.open(self.path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)), "rb"
            ) as f:
                s = os.fstat(f.fileno())
                if not stat.S_ISREG(s.st_mode) or not os.path.samestat(initial, s):
                    raise ValueError
                identity = s.st_dev, s.st_ino
                f.seek(self.offset - len(self.anchor))
                if (
                    identity != self.identity
                    or s.st_size < self.offset
                    or f.read(len(self.anchor)) != self.anchor
                ):
                    self.reset()
                    self.identity = identity
                f.seek(self.offset)
                while f.tell() < s.st_size:
                    line = f.readline(MAX + 1)
                    if not line:
                        break
                    if len(line) > MAX:
                        self.skipping = True
                        self.reducer.data["degraded"] = True
                    if line.endswith(b"\n"):
                        if not self.skipping:
                            self.reducer.feed(line)
                        self.skipping = False
                    elif not self.skipping:
                        break
                    self.offset = f.tell()
                    self.anchor = line[-96:]
                writer = (
                    "Waiting for newline"
                    if self.offset < s.st_size or self.skipping
                    else "Watching"
                )
        except (OSError, ValueError):
            self.identity = None
            writer = "File unavailable · historical"
        state = self.reducer.data.copy()
        if self.demo:
            state["hostname"] = {"v": "demo-host", "t": None}
            if state.get("event"):
                if self.shift is None:
                    self.shift = (
                        int(
                            time.time()
                            - datetime.fromisoformat(state["event"]).timestamp()
                        )
                        - 60
                    )

                def shift(t):
                    return (
                        datetime.fromisoformat(t) + timedelta(seconds=self.shift)
                    ).isoformat()

                state["event"] = shift(state["event"])
                for key, item in list(state.items()):
                    if isinstance(item, dict) and item.get("t"):
                        state[key] = dict(item, t=shift(item["t"]))
                        if item.get("reset"):
                            state[key]["reset"] += self.shift
        return dict(
            state,
            writer=writer,
            file="demo.jsonl" if self.demo else str(self.path),
            demo=self.demo,
        )


def watch(reader, publish):
    if sys.platform != "linux":
        previous = None
        while True:
            try:
                s = reader.path.lstat()
                signature = (s.st_dev, s.st_ino, s.st_mtime_ns, s.st_size)
            except OSError:
                signature = ()
            if signature != previous:
                snapshot = reader.snapshot()
                publish(snapshot)
                previous = signature if snapshot["writer"] != "File unavailable · historical" else None
            time.sleep(0.5)
    libc = ctypes.CDLL(None, use_errno=True)
    fd = libc.inotify_init1(os.O_CLOEXEC | os.O_NONBLOCK)
    if fd < 0:
        raise OSError(ctypes.get_errno(), "inotify")
    name = os.fsencode(reader.path.name)
    try:
        while True:
            wd = libc.inotify_add_watch(fd, os.fsencode(reader.path.parent), 0xFCE)
            state = reader.snapshot()
            if wd < 0:
                state["degraded"] = True
            publish(state)
            deadline = time.monotonic() + 15
            burst = False
            while time.monotonic() < deadline:
                if not select.select([fd], [], [], max(0, deadline - time.monotonic()))[
                    0
                ]:
                    break
                buf = os.read(fd, 65536)
                pos = 0
                while pos < len(buf):
                    _, mask, _, size = struct.unpack_from("iIII", buf, pos)
                    pos += 16
                    if not burst and (
                        not size or buf[pos : pos + size].rstrip(b"\0") == name
                    ):
                        deadline = time.monotonic() + 0.18
                        burst = True
                    pos += size
    finally:
        os.close(fd)
