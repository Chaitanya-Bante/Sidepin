"""Sidepin's desktop entry point. One process owns the window and helper."""
import os
from pathlib import Path
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import webbrowser

from sidepin.server import Server
from sidepin.watcher import Reader, validate, watch

DEMO = Path(__file__).resolve().parent / "tests" / "fixtures" / "demo.jsonl"


def main():
    root = tk.Tk()
    root.title("Sidepin")
    root.resizable(False, False)
    panel = ttk.Frame(root, padding=22)
    panel.pack()
    ttk.Label(panel, text="Sidepin", font=("TkDefaultFont", 20, "bold")).pack(anchor="w")
    status = tk.StringVar(value="Choose a Codex session or explore the demo.")
    ttk.Label(panel, textvariable=status, padding=(0, 12)).pack()
    url = None

    def open_monitor():
        if not webbrowser.open(url):
            copy_url()

    def copy_url():
        root.clipboard_clear()
        root.clipboard_append(url)
        status.set("Private link copied. Paste it in your browser.")

    def start(demo=False):
        nonlocal url
        path = DEMO
        if not demo:
            folder = Path(os.environ.get("CODEX_HOME", "~/.codex")).expanduser() / "sessions"
            selected = filedialog.askopenfilename(parent=root, title="Choose a session",
                initialdir=str(folder if folder.is_dir() else Path.home()),
                filetypes=[("Codex session", "*.jsonl")])
            if not selected:
                return
            path = Path(selected)
        try:
            validate(path)
            with path.open("rb"):
                pass
            try:
                server = Server(8765)
            except OSError:
                server = Server(0)
        except (OSError, ValueError):
            messagebox.showerror("Sidepin", "Choose a readable regular session file and check loopback access.")
            return
        url = f"http://127.0.0.1:{server.server_port}/#{server.key}"
        threading.Thread(target=server.serve_forever, daemon=True).start()
        threading.Thread(target=watch, args=(Reader(path, demo), server.publish), daemon=True).start()
        status.set("Demo running locally." if demo else "Watching one session on this computer.")
        choose.configure(text="Open monitor", command=open_monitor)
        sample.configure(text="Copy private link", command=copy_url)
        close.configure(text="Stop and quit")
        open_monitor()

    choose = ttk.Button(panel, text="Choose session…", command=start)
    sample = ttk.Button(panel, text="Try demo", command=lambda: start(True))
    close = ttk.Button(panel, text="Quit", command=root.destroy)
    for button in (choose, sample, close):
        button.pack(fill="x", pady=4)
    choose.focus_set()
    root.mainloop()


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        from sidepin.server import ASSETS, ROOT
        assert all((ROOT / asset).is_file() for asset in ASSETS.values())
        assert Reader(DEMO, True).snapshot()["context-remaining"]["v"] == 63
        with Server(0):
            pass
    else:
        main()
