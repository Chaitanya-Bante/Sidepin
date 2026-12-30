# Sidepin

Monitor one local Codex session in your browser. See remaining context, five-hour and weekly limits, task progress and recorded text sources. Choose Midnight Arcade or Shareware Installer.

**[Download Sidepin](https://github.com/Chaitanya-Bante/Sidepin/releases/latest)** · [Share the project](https://github.com/Chaitanya-Bante/Sidepin) · [Shareware preview](docs/installer-1440.png)

![Midnight Arcade with synthetic readings](docs/1440.png)

## Start without a terminal

Download the archive for your computer under **Assets** on the release page. The desktop packages include Python. GitHub’s automatic source archives are for developers.

| System | Archive | Open after extracting |
| --- | --- | --- |
| Windows x64 | Sidepin-Windows-x64.zip | Extract All, then double-click Sidepin.exe in the Sidepin folder |
| Linux x64 with a graphical desktop | Sidepin-Linux-x64.tar.gz | Extract with your archive manager and double-click Sidepin. If needed, enable execution under Properties → Permissions |
| macOS Apple silicon | Sidepin-macOS-ARM64.zip | Unzip and move Sidepin.app to Applications |
| macOS Intel | Sidepin-macOS-X64.zip | Unzip and move Sidepin.app to Applications |

Keep the entire extracted folder together. Builds are unsigned and systems may block them. Verify the source and release checksums before running. Use the source instructions below if your system blocks unsigned apps. Other architectures and older OS versions haven’t been verified.

1. Open Sidepin and click **Try demo** to explore synthetic readings, or **Choose session** to select a local Codex rollout ending in .jsonl. The picker starts in the sessions folder when present.
2. Your default browser opens automatically. For the Codex built-in browser, click **Copy private link** and paste the full address into its address bar on the same machine.
3. Keep the launcher open. Click **Stop and quit** to stop monitoring. Relaunch to change sessions. Sidepin never automatically follows another chat.

Live mode requires local Codex session files. Look in `~/.codex/sessions` on Linux or macOS, `%USERPROFILE%\.codex\sessions` on Windows, or the sessions directory in your custom CODEX_HOME. Cloud-only sessions require a local copy. The demo works without Codex.

**Share the GitHub link only.** The browser address contains a temporary access key. Each person runs their own helper. No installation inside Codex, account credentials or hosted telemetry service is required.

## Run from source

Install Python 3.10 or newer. The desktop launcher also needs Tkinter, often packaged as `python3-tk` on Linux. Download and extract the source or run these commands. On Windows replace `python3` with `py -3`.

```bash
git clone https://github.com/Chaitanya-Bante/Sidepin.git
cd Sidepin
python3 Sidepin.pyw
```

For command-line mode, choose one of the following commands from the project directory.
```bash
python3 sidepin.py --demo
python3 sidepin.py --choose
python3 sidepin.py --port 8765 /path/to/owned-session.jsonl
```

Open the **entire printed URL** in a browser on the same loopback network. Treat the fragment like a password. It is valid until the helper stops. Keep the terminal open. Stop with Ctrl+C and start again to change pins. A restart requires opening the new URL. The chooser lists modification times and short file IDs under CODEX_HOME/sessions or ~/.codex/sessions. It never selects automatically.

**DEMO** replays synthetic data with timestamps shifted once at launch. File mode always uses the recorded timestamps. Connected describes the helper connection. Started, Complete and Aborted are the last recorded events. A quiet or delayed writer can leave old readings on screen. Context is estimated from the latest reported usage. Quotas are historical snapshots and never refill automatically. Select a cabinet for details or use the gold strip to reveal paths.

Customize controls the rail and compact mode. Monitor keeps fixed readings. Use Tab and Enter to operate controls, Escape to discard edits and arrow buttons to move fields when unfiltered. Preferences are local to the browser origin, including the port. If storage is blocked, changes last for the current page.

The helper binds IPv4 loopback only. On Linux it watches the parent directory, combines changes for 180 ms and reconciles every 15 seconds. On other systems it checks file metadata every half second. It skips records over 1 MiB and marks partial coverage. Use trusted rollouts only. The authenticated page receives file and directory paths, branch, thread names and other allowlisted metadata that could themselves contain private information. Keep screenshots private. It never sends raw events to the browser or accesses a model or account.

Run `python3 -m unittest discover -s tests -v` from here. See [coverage](docs/parity.md), [measurements](docs/verification.md) and [backlog](BACKLOG.md).

The Midnight Arcade room and satellite are original SVG assets. Press Start 2P is bundled under the [SIL Open Font License](web/themes/midnight-arcade/LICENSES.md). The manifest uses a 320 × 160 grid with screen rectangles in x, y, width, height order. Keep local assets in the server allowlist when changing themes.


The context meter fills in steps, changed cabinet readings briefly brighten and Customize slides in. The satellites drift continuously and small stars glow on the center screen. Turn off Continuous motion in Customize and save to stop the loop. It also stops while the page is hidden, while a dialog is open, or when the system requests reduced motion.

Open **Context breakdown** under the meter to see the latest token split and a separate chart of recorded text by source. The chart measures characters through the latest snapshot. Exact per-source token counts are unavailable. See [calculation details](docs/parity.md#context-breakdown).

Choose **Shareware Installer** or **Midnight Arcade** in the header. Changing themes keeps the current session, live stream and selected fields. The choice persists for this browser and port. Use Customize → Continuous motion to stop the bird, lake reflections and logo lighting. System reduced motion also disables them.

[Shareware desktop](docs/installer-1440.png) · [Shareware narrow pane](docs/installer-360.png)
