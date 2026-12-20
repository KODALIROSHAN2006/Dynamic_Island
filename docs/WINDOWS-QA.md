# Windows verification since v1.0

Windows 11 x64 build 26300, CPython 3.13.17, PyInstaller 6.22.3 and Qt for Python 6.12.1.
The baseline at `c126785` had one failing test out of 123 when launched through
a relative virtual environment path. Windows normalized the shortcut target but
the app compared the original path. The baseline also produced 65 mypy errors.

## Latest local build (not a GitHub release)

The installed local v1.1 EXE SHA-256 is
2d29be5f3837557be113ddff439e4b0c98f11b0b0738001e5bd607aaeac7afd1.
The Windows suite passed 201 cases, and the exact standalone artifact passed
the isolated smoke test and exported 122 embedded notice files. The local
animation starts on a visibly falling frame and holds visible artwork through
the close; the underlying private GIF is not included in the EXE. A real
hardware compatibility matrix and a clean Windows machine check remain open.

## Checks performed

| Area | Evidence | Limit |
| --- | --- | --- |
| Desktop | 133 unittest cases passed. Ruff and strict mypy passed on the configured paths. The offscreen smoke test and 34 views at 100%, 125%, 150% and 200% passed. | Virtual rendering checks control bounds. Physical DPI transitions, screen readers and every visual state remain unverified. |
| Music and controls | Playback timing, lyric parsing, mocked volume, left swipe from the right edge and simulated capture stop/restart passed. | Live player, brightness and media hardware coverage is incomplete. |
| Startup | A real WScript shortcut was saved, read and removed in a temporary folder. Disabled approval and write failures were simulated. | No interactive sign-out or sign-in. No change to the tester's real Startup folder. |
| Bluetooth and power | Simulated Stereo and Hands-Free names, stale results, loss of the last audio output and reconnect passed. Power fixtures exercised 19%, 20%, 21% and 100%. | No physical radio, earbuds, charger or battery test. |
| Weather | Saved and reloaded all three locations and the university alias. Both city names returned live geocoding results. All three locations returned live forecasts. The campus name uses the bundled alias. | No live geocoder hit for either campus name. Automatic location permission varies by user. |
| Assistant | Synthetic Gemini, local relay and OpenRouter tests covered automatic search, tool rejection, free routing and credential handling. | No live account, paid request or provider quota test. |
| Other tools | Clipboard filtering, pinning and consent, synthetic QR decoding, Pomodoro, study forms, alerts, resources and navigation have automated coverage. | No exhaustive manual review of every workflow. |
| Dependencies | pip check, pip-audit on the pinned Windows constraints and npm audit reported no issues. Node 24 TypeScript and Vite builds passed. | Advisory checks cannot establish that all native libraries are safe. |

## Performance sample

One offscreen run with background services disabled used `python tools/benchmark.py . --seconds 15`.
Idle showed zero paint events in the sample, with working set 85,041,152 to
85,045,248 bytes. Median menu dispatch was 1.62 ms across 15 samples and the
timer generated 62.5 paint events per second. These numbers do not establish
a speedup, sustained frame rate, live CPU use or long-term memory stability.

## Local build evidence

The following SHA-256 values identify **unpublished development executables**.
Rebuilds can differ. Use the [component inventory](WINDOWS-INVENTORY.csv) and
[replacement procedure](REBUILD.md) to inspect the libraries.

| One-file build | SHA-256 |
| --- | --- |
| Baseline Qt 6.12.1 | `265c494c84ba764052a9aef48b1330227b42fcf0b8addebcae59f69f4c172caa` |
| Replacement Qt 6.12.0 | `b7443d963fdbfff489cf4281544a247fc319ffd47060db9d1df407d511707b99` |

Both x64 GUI executables ran from an empty working directory with system-only PATH
and temporary profile directories. The host had Python installed. Each archive
contained 314 outer entries. All 94 native files matched local distribution or
CPython bytes. All 34 Qt, plugin, PySide and Shiboken component hashes changed
in the replacement build. Both passed offscreen startup and exported all 61
notice files byte-for-byte. Scans for known profile files, the local user path
and common key formats found no matches. Pattern scans have limited coverage.

The hosted builder identified three CI build paths in NumPy's wheel configuration.
These belong to the wheel publisher. The inspection matches the configuration source
SHA-256 and compiled code before classifying those exact constants. A changed
module, another module with the same paths or an unfamiliar wheel fails inspection.

On GitHub's runner, the PyInstaller QtNetwork hook also found two optional
OpenSSL DLLs outside the pinned packages. The recipe excludes those host copies.
Inspection requires the CPython SSL and crypto DLLs and Qt's Windows Schannel
plugin present in both local builds above. The inspector still rejects either
extra DLL or any unidentified native component.

## Remaining release checklist in priority order

1. **Hold public distribution.** Both `--check-distribution` and `package.ps1 -Existing`
   refused packaging. Reconcile wheel patches, build options, recipient source delivery,
   Qt modules and plugin terms with the exact build. Verify complete transitive notices
   including Microsoft runtimes, software OpenGL, image codecs and audio libraries.
   The [inventory](THIRD-PARTY-INVENTORY.md) tracks the review. A wheel byte match
   or successful launch alone cannot close it.
2. **Test on a fresh Windows 11 x64 system without Python.** Launch the exact single
   EXE in a new user profile, check for unexpected data, quit and relaunch. Enable
   startup, sign out and back in, confirm one instance. Disable and repeat, confirming
   no instance. Keep the executable in the same folder throughout.
3. **Use real devices.** Select the earbuds as default output. Connect, disconnect,
   toggle Airplane mode and reconnect. Check both profiles, battery reporting and
   the laptop charger. Keep Do Not Disturb off and leave fullscreen during testing.
4. **Only after clearance**, run the release verifier on the exact proposed assets,
   publish a new version and compare the public download hash. Keep v1.0 available.
