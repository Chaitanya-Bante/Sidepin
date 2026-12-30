# Verification on Linux

Tested with Python 3.10 and headless host Google Chrome 159.0.8154.112, December 29, 2026. Only synthetic recordings were used. The Desktop browser inventory returned “The browser access host is unavailable”. No matching Codex package appeared in dpkg-query. Desktop package, rendering and shared loopback remain unverified. No local copy of the supplied reference was present. Visual review used the written landmarks.

## Measurements

One foreground Chrome page used streaming fetch. A temporary copy of demo.jsonl pinned on port 8765 received 30 alternating task_complete and task_started events. Each append was timed through the first requestAnimationFrame after a frame observing the new visible cabinet text. This estimates paint latency and includes the watcher delay. It does not measure physical display output.

| Metric | Measured | Target |
|---|---:|---:|
| Append p95, nearest rank | 201 ms (199–207 ms range) | <1 s |
| Pinned helper peak RSS | 21,264 KiB | <30 MiB |
| Pinned helper idle CPU over 60 seconds | 0 ticks | <1% of one core |
| Demo peak helper RSS | 21,600 KiB | <30 MiB |
| Demo idle helper CPU over 60 seconds | 2 ticks, 0.033% | <1% of one core |

Both helper runs showed three threads with an open page. CPU values come from process user plus system ticks at 100 Hz. Peak memory uses Linux VmHWM. In the separate demo test the Chrome process group used 19 ticks (0.32% of one core) and ended at 986,316 KiB summed RSS. This includes browser overhead and double counts shared pages. These small-fixture observations do not establish a bound for long or unusually large recordings.

## Checks

- All 15 tests passed with `python3 -m unittest discover -s tests -v`. They cover the catalog, reducer, malformed and partial writes, symlinks, file replacement, HTTP boundaries and snapshot deltas.
- ss confirmed 127.0.0.1 only. Keyless curl returned 403. Chrome observed local HTML, CSS, JavaScript, manifest, SVG and font requests plus one event stream. No external page requests were observed.
- Chrome recovered from an aborted initial stream. After helper restart the old tab showed disconnection and rejected the rotated key. Live fixture checks covered metadata only, context invalidation, expired zero, truncation, deletion and recreation.
- Checked empty selection, all 33 enabled, filtered move controls, keyboard move and Escape, focus return, preview versus save, reload, duplicate and unknown IDs, compact mode, monochrome and effects switches, missing scene and missing theme CSS. Full assistive technology and contrast audits remain open.
- Full-page captures at [1440 × 900](1440.png), [1366 × 768](1366.png), [1024 × 768](1024.png), [600 × 800](600.png), [360 × 740](360.png) and [320 × 700](320.png). The 1366 viewport held the full monitor. Narrower pages scroll vertically and the rail scrolls internally. Also see [compact](compact.png) and [customize](customize.png).
- Real records and live CLI values remain unverified. See [field qualifications](parity.md). No earlier backlog records were available.

## Midnight Arcade refinement

A subsequent Desktop check reached the authenticated synthetic demo in the built-in browser at a narrow pane width. The monitor displayed context, limits and checklist progress. Customize opened and Escape returned focus to its trigger. Desktop append timing and package version remain unverified.

All 15 Python tests passed separately from the Chrome checks. The browser checks covered 320, 360, 600, 1024, 1366 and 1440 px layouts, keyboard reordering, compact view, save, cancel, empty and all selections, missing artwork, retry, compaction, deletion and recovery. The screenshots show synthetic data. Measurements above belong to the earlier build.

Chrome motion captures used explicit animation timestamps at 1024 × 768. The drawer moved from the right over 240 ms. With reduced motion enabled it appeared immediately at the final position. Escape closed it immediately. No animations remained 350 ms after dismissal. These observations describe the animation states and do not measure frame rate.

## Live connection and continuous motion

Desktop successfully opened a helper pinned to the current chat after matching the thread ID and session metadata. Used tokens, source time, cached input and text totals changed in the open breakdown without a reload. The main reading matched after dismissal. No private screenshots or session records were saved.

Chrome passed keyboard open and Escape focus return, the 100-cell grid and dialog width checks at 320, 360, 600, 1024 and 1440 px. Verified animation loops in normal mode and none with reduced motion or a saved disabled preference. The new motion option supersedes the original static idle graphics requirement. Earlier overhead measurements predate it. All 17 Python tests passed. [Synthetic breakdown](context.png).

## Three equal readings

Desktop reconnected to the pinned session after refresh and displayed all three percentages and the two reset times together. Chrome synthetic checks covered widths 320, 360, 600, 1024, 1366 and 1440 px, keyboard navigation, missing data, expiration and compaction. All 17 unit tests passed.

## Theme selection

Desktop reconnected on the same port after a helper restart. Selecting Shareware Installer in the live tab retained the thread pin and the token count advanced. Chrome verified one stream across theme changes, persisted selection on reload, keyboard switching, compact mode, dialogs, and reduced motion. Four continuous CSS animations (bird movement and wing motion, reflections and logo lighting) stopped with reduced motion. Reviewed synthetic captures at [1440](installer-1440.png), [1024](installer-1024.png), [600](installer-600.png) and [360](installer-360.png) pixels. All 18 unit tests passed, including local theme asset access. CPU and frame rate have not been remeasured for this theme.

## Desktop launcher

The Linux graphical smoke test invoked Try demo, read a synthetic snapshot over the authenticated link, confirmed Open monitor reused that address, then invoked Stop and quit. Browser dispatch was simulated for that test. The bundled self-test checks local resources, demo reduction and loopback binding. It does not validate native OS launch policies or every display configuration.

The release pipeline targets Linux x64, Windows x64 and both Mac architectures. The downloadable archives are unsigned. A successful build on a hosted runner does not certify the GUI on every consumer machine.
