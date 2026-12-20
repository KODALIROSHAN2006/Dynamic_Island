# Historical Windows Dynamic Island 2.1 verification

See [current Windows checks and limitations](WINDOWS-QA.md) for the post-v1.0 source.

> Historical restoration record from before the public v1.0 release. References to
> matching prior renders and to the old earbud sprite are not claims about current
> authorship or current test coverage. See [current provenance](PROVENANCE.md).

## What changed

- Ported the post-removal local desktop layout, black palette, Segoe UI Variable typography, Lucide paths, navigation, player and original earbud motion. The local implementation takes precedence over the older repository images.
- Reduced the menu to six actions and Settings to four rows. Removed the previous extra desktop panels, their workers and shortcuts. Retained the target weather service, QR decoder, update checks, packaging and Git repository.
- Isolated the target's direct-file shelf layout from the reference's nested data layout. The migration stages verified copies and leaves originals intact. The local migration rehearsal preserved all seven indexed entries, settings and place.
- Preserved right-click, middle-click, 400 ms hold, scroll direction, swipes and keyboard navigation. Click outside now works across panels. The idle clock has no shelf counter.
- Cached fonts, icons, shadows, cover art and thumbnails. Limited redraws to transitions and changed state. Reduced polling of paused sessions, volume, brightness and Bluetooth. Debounced city lookups, rejected stale results, serialized live settings writes and suppressed unnecessary loopback processing. Six independent lyric providers still run concurrently.
- Updated the release feed, product name, installer, offline documentation, demos, packaging checks and automation.

## Measurements

Windows 11 build 26300, x64, 12 logical processors. A single process ran offscreen in a temporary profile. CPU is process CPU divided by the logical processor count. Values below are individual runs, not a guarantee.

| Scenario | Previous target | Restored UI |
| --- | ---: | ---: |
| Windows workers enabled, paused media and idle, 30 s | 1.808% CPU | 0.625% CPU |
| Paint events in that run | 1,569 | 15 |
| Working set change | +1,060,864 B | +98,304 B |
| Static clock, workers off, 10 s | 0 paints | 0 paints |
| Median right-click dispatch, 15 samples | 1.24 ms | 0.89 ms |

The comparison was taken during restoration, before the final shadow cache and input refinements. A subsequent 90-second worker-free run of the final desktop source measured 2 paints, 0.008% CPU and a working set of 84,213,760 to 84,193,280 bytes. The menu dispatch median in that run was 2.61 ms. A five-second active countdown produced 62.6 Qt paints per second. These measure application events, not physical display latency or sustained frame delivery. Long-duration memory stability remains unverified.

Repeat with `python tools/benchmark.py . --live --seconds 30` or omit --live for isolated GUI measurements. Live mode contacts enabled services and reads Windows session data.

## Parity and test coverage

The comparison below records the restoration baseline. The subsequent customization centers notification content, uses the original earbud sprite in the expanded clock, and restores the borderless timer with Pomodoro. These views intentionally differ from the reference. A new test checks preset selection and both Pomodoro phases.

| Area | Evidence |
| --- | --- |
| Native layouts | 28 Qt views at 100%, 125%, 150% and 200% device pixel ratios. All hit targets within bounds. 104 of 112 images identical. Settings and Update differed only in version text. Normalizing the display version gave 112 identical images. |
| Menu and settings | Qt navigation, icon layouts, six ordered rows, appearance choices, Quick controls, expand/collapse, swipe and scrolling tests |
| Player and sound | Clock corrections, lyrics provider concurrency, mocked application volume, audio worker start and stop |
| Timer | Ring, pause and alarm cleanup tests |
| Weather | City search, stale result handling and location migration |
| Shelf and privacy | Drop, deduplication, corruption recovery, import checks and inactive automatic capture timers |
| QR | Generated QR image decoded locally, physical multi-display capture not exercised |
| Updates | Target URL, version comparison, digest failure and mocked installer handoff. No release published. |
| Build | 32 unit and Qt tests passed. Ruff, strict mypy on 20 application files, pip check, source smoke test and PyInstaller build checked locally. |

Generate comparable screenshots with `python tools/render.py . build/current gif`. Use a separate process to render the reference source into build/ref, then run `python tools/compare.py build/ref build/current`. Demo inputs are fixed. The comparison does not exercise the Windows compositor.

## Remaining validation

Check Windows 10, other display resolutions, real mixed-DPI monitors, standby and resume, sign-in startup, physical Bluetooth and power changes, supported monitor brightness, actual media-session switching, QR capture, extended use and clean installation/removal. Test the updater against a real release only after approval. Release binaries are unsigned.
