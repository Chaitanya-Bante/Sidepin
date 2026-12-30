import argparse, os, re
from datetime import datetime
from pathlib import Path
from sidepin.server import Server
from sidepin.watcher import Reader, validate


def choose():
    root = Path(os.environ.get("CODEX_HOME", "~/.codex")).expanduser() / "sessions"
    files = []
    for path in sorted(root.rglob("*.jsonl"), reverse=True):
        try:
            s = validate(path)
        except (OSError, ValueError):
            continue
        match = re.search(r"([a-f0-9]{12})\.jsonl$", path.name, re.I)
        files.append(path)
        print(
            len(files),
            datetime.fromtimestamp(s.st_mtime).strftime("%F %T"),
            match[1] if match else "unknown",
        )
    if not files:
        raise ValueError("No sessions found")
    n = int(input("Session number? "))
    if not 1 <= n <= len(files):
        raise ValueError("Invalid selection")
    return files[n - 1]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8765)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--demo", action="store_true")
    g.add_argument("--choose", action="store_true")
    g.add_argument("file", type=Path, nargs="?")
    args = p.parse_args()
    try:
        path = (
            Path(__file__).parent / "tests/fixtures/demo.jsonl"
            if args.demo
            else choose() if args.choose else args.file
        )
        path = path.expanduser().absolute()
        validate(path)
        with Server(args.port) as server:
            server.run(Reader(path, args.demo))
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError, OverflowError) as e:
        p.error(e.strerror if isinstance(e, OSError) else str(e))


if __name__ == "__main__":
    main()
