<div align="center">

# Dynamic Island for Windows

**Your music, Bluetooth devices, and everyday tools, one click away.**

A floating desktop widget for Windows 11, built with Python and PySide6. Maintained by [Kodali Roshan](https://github.com/KODALIROSHAN2006).

[Download Dynamic Island.exe](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/download/v1.0/Dynamic.Island.exe) · [v1.0 release](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0) · [User guide](docs/USER-GUIDE.md)

</div>

## Run it on Windows

1. On a Windows 11 x64 PC, open the [v1.0 release](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0). Sign in to GitHub with access to this private repository.
2. Under **Assets**, download **Dynamic Island.exe**. No installer, Python setup, or ZIP extraction is needed. **Source code (zip)** and **Source code (tar.gz)** are for building the app, not running it.
3. Quit any previous copy of Dynamic Island, then open the new EXE. Right-click the pill to find Settings and the rest of the tools.

The EXE is unsigned, so Windows may show a publisher warning. Verify the download before running it.

| Download | Size |
| --- | ---: |
| Dynamic Island.exe | 87.8 MB |
| Source code ZIP | About 3.1 MB |

**EXE SHA-256:** `c00d6f66c0340584bbf5bbb64f455ca2e536b37b0bb2ff0a61674c6c664bd578`

### What’s in v1.0

- **Bluetooth:** Earbuds, headsets, and speakers have matching connect/disconnect icons. Device names are centered at the same font size in connect pop-ups. Earbuds retain their connect animation.
- **Assistant:** Use your own Gemini or OpenRouter key. Direct Gemini sends text without Google Search; availability depends on your provider and quota. Smart Search matches can open the relevant app screen.
- **Media and everyday tools:** Playback controls, Clipboard History, Timer & Pomodoro, Study Hub, Weather, System Monitor, and Screen QR Code.

The release’s two source downloads contain the app source used for this EXE, plus this README and the project’s build instructions.

The packaged EXE passed a startup check on the development laptop. A separate clean Windows PC and every Bluetooth device have not been verified. Your settings and API keys are not included; features such as brightness, media controls, and battery readings depend on what Windows and your hardware support. See [Privacy](PRIVACY.md).

<p align="center"><img src="docs/images/preview-compact.png" width="258" alt="Compact music player with album artwork and an equalizer"><br><sub>Compact player · local preview</sub></p>

## Using the Island

The Island sits at the top of your display. Click to expand the current view, right-click for the app menu, or middle-click for quick controls. Choose a light or dark appearance and customize the pill size, spacing and accent in Settings.

<table width="100%" align="center">
  <tr>
    <th width="50%" align="center" scope="col">Clock and connections</th>
    <th width="50%" align="center" scope="col">Expanded player (local preview)</th>
  </tr>
  <tr>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-clock.png" width="320" alt="Clock and connections"></td>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-media.png" width="320" alt="Expanded music player with artwork, lyrics, seek bar, volume and playback controls"></td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top"><sub>Expand the pill to see local time, weather, battery, and connected audio-device status.</sub></td>
    <td width="50%" align="center" valign="top"><sub>See artwork and available synced lyrics; play, pause, skip, or seek from the player.</sub></td>
  </tr>
  <tr>
    <th width="50%" align="center" scope="col">App menu</th>
    <th width="50%" align="center" scope="col">Study Hub</th>
  </tr>
  <tr>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-menu.png" width="320" alt="App menu"></td>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-study.png" width="320" alt="Study Hub"></td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top"><sub>Right-click the pill to open tools, settings, and productivity panels.</sub></td>
    <td width="50%" align="center" valign="top"><sub>Track tasks and keep notes, reminders, and calendar events in one place.</sub></td>
  </tr>
</table>

*Screenshots and pop-ups are rendered from the Windows app with sample data.*

## Pill shortcuts

<p align="center"><img src="docs/images/gesture-map.svg" width="610" alt="Left side of the pill controls brightness and the right side controls system volume"></p>

| Do this | Get this |
| --- | --- |
| **Left-click** the pill | Expand or collapse the clock, music player, or timer. |
| **Right-click** | Open the app menu. |
| **Middle-click** or **hold the left button** | Open Quick Controls. |
| **Scroll over the left half** | Adjust brightness on supported displays. |
| **Scroll over the right half** | Adjust Windows system volume. |
| **Drag left / right** | Play the next / previous track on supported players. |
| **Ctrl + scroll** | Switch between available media sessions. |

**[Read the step-by-step user guide](docs/USER-GUIDE.md)** for keyboard shortcuts, setup, and instructions for each feature.

## What you can do

- **Music:** View artwork and synchronized lyrics when available. Play, pause, skip, seek, or adjust per-app volume when the player supports it.
- **Clipboard History:** Find and reuse recently copied text, links, files, and screenshots.
- **Timer & Pomodoro:** Start a countdown or a focus session, and pause or stop it from the expanded pill.
- **Study Hub:** Keep tasks, notes, reminders, classes, and exams together. Import an iCalendar file and get an Island alert for dated items when the app is running.
- **Weather and system status:** Choose a city for current conditions and an hourly forecast, view CPU and memory, and see battery or audio-device status where Windows provides it.
- **Screen QR Code:** Scan the screen or a selected area locally. The decoded result is copied to your clipboard.
- **AI Assistant:** Connect Gemini or OpenRouter with your own key under **Settings → AI Provider**. OpenRouter is configured for free models only; availability and limits vary. The rest of the app works without an AI key.

## Screen gallery
These screenshots show example views with sample data. Some previews predate the latest layout tweaks. [See Settings](docs/images/preview-settings.png) or [watch the player expand](docs/images/music.gif).

<table width="100%" align="center">
  <tr>
    <th width="50%" align="center" scope="col">Clipboard History</th>
    <th width="50%" align="center" scope="col">Timer &amp; Pomodoro</th>
  </tr>
  <tr>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-clipboard.png" width="320" alt="Clipboard History"></td>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-timer-setup.png" width="320" alt="Timer and Pomodoro"></td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top"><sub>Find and reuse recent clipboard items.</sub></td>
    <td width="50%" align="center" valign="top"><sub>Pick a preset or start a 25-minute focus session followed by a break.</sub></td>
  </tr>
  <tr>
    <th width="50%" align="center" scope="col">Quick Controls</th>
    <th width="50%" align="center" scope="col">Hourly forecast</th>
  </tr>
  <tr>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-quick-controls.png" width="320" alt="Quick Controls"></td>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-weather.png" width="320" alt="Hourly forecast"></td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top"><sub>Middle-click the pill for shortcuts, playback, brightness, volume, and focus controls.</sub></td>
    <td width="50%" align="center" valign="top"><sub>See current conditions and the next few hours for your selected city.</sub></td>
  </tr>
  <tr>
    <th width="50%" align="center" scope="col">System Monitor</th>
    <th width="50%" align="center" scope="col">Screen QR Code</th>
  </tr>
  <tr>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-system-monitor.png" width="320" alt="System Monitor"></td>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-screen-qr.png" width="320" alt="Screen QR Code"></td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top"><sub>Check CPU and memory use and glance at recent CPU activity.</sub></td>
    <td width="50%" align="center" valign="top"><sub>Scan all screens or select an area with a QR code.</sub></td>
  </tr>
  <tr>
    <th width="50%" align="center" scope="col">AI Assistant</th>
    <th width="50%" align="center" scope="col">Appearance</th>
  </tr>
  <tr>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-ai-assistant.png" width="320" alt="AI Assistant"></td>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-appearance.png" width="320" alt="Appearance"></td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top"><sub>Ask a question and follow up after connecting your own Gemini or OpenRouter key.</sub></td>
    <td width="50%" align="center" valign="top"><sub>Choose a theme, adjust the pill size and gap, or set the accent color.</sub></td>
  </tr>
</table>

## Pop-up gallery
[Watch a Bluetooth pop-up preview](docs/images/earbuds-procedural.gif) (sample data; animation may differ from the packaged build).

These notices appear on the Island when something changes. What appears can depend on your device, player, and notification settings.

<table width="100%" align="center">
  <tr>
    <th width="50%" align="center" scope="col">Bluetooth connected</th>
    <th width="50%" align="center" scope="col">Bluetooth disconnected</th>
  </tr>
  <tr>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-bluetooth-connected.png" width="300" alt="Bluetooth connected"></td>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-bluetooth-disconnected.png" width="300" alt="Bluetooth disconnected"></td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top"><sub>Centers the device name at a consistent size. Shows battery when Windows reports it.</sub></td>
    <td width="50%" align="center" valign="top"><sub>Shows the disconnected device’s name and matching icon.</sub></td>
  </tr>
  <tr>
    <th width="50%" align="center" scope="col">Now Playing pop-up</th>
    <th width="50%" align="center" scope="col">Charging</th>
  </tr>
  <tr>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-now-playing.png" width="300" alt="Now Playing pop-up"></td>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-charging.png" width="300" alt="Charging"></td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top"><sub>Shows artwork and track information when playback changes.</sub></td>
    <td width="50%" align="center" valign="top"><sub>Shows the power status and current battery percentage.</sub></td>
  </tr>
  <tr>
    <th width="50%" align="center" scope="col">Volume</th>
    <th width="50%" align="center" scope="col">Brightness</th>
  </tr>
  <tr>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-volume.png" width="300" alt="Volume"></td>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-brightness.png" width="300" alt="Brightness"></td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top"><sub>Shows the new level as you adjust system volume.</sub></td>
    <td width="50%" align="center" valign="top"><sub>Shows the new level when brightness changes on a supported display.</sub></td>
  </tr>
  <tr>
    <th width="50%" align="center" scope="col">Timer finished</th>
    <th width="50%" align="center" scope="col">Network connected</th>
  </tr>
  <tr>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-timer-finished.png" width="300" alt="Timer finished"></td>
    <td width="50%" align="center" valign="middle"><img src="docs/images/preview-network-connected.png" width="300" alt="Network connected"></td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top"><sub>Shows that a countdown has ended. Click the alert to dismiss it.</sub></td>
    <td width="50%" align="center" valign="top"><sub>Shows a short network-change notice when the connection changes.</sub></td>
  </tr>
</table>

## Build from source

The native app is written in Python with PySide6. From the project root in PowerShell with Python 3.13 x64:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt -c constraints-win64.txt
.\.venv\Scripts\python.exe main.py
```

Run `.\.venv\Scripts\python.exe main.py --smoke-test` to check the desktop renderers without using your live profile. Use `.\.venv\Scripts\python.exe build.py` to build the Windows executable.

### How the app is organized

The native entry point in [main.py](main.py) starts a Qt window and opens the Windows user profile. [Core](island/core) holds settings, study data, timers and notification rules. The [coordinator](island/services/coordinator.py) schedules work, calls [Windows adapters](island/adapters) and delivers results to the [UI](island/ui). The separate [web companion](src) uses [server.ts](server.ts). It is excluded from the desktop EXE.

[Contributing and tests](CONTRIBUTING.md) · [Security reports](SECURITY.md) · [Change history](CHANGELOG.md)

## Credits and licensing

Maintained by Kodali Roshan, with development assistance from OpenAI Codex and Anthropic Claude. Not affiliated with or endorsed by Apple.

Original Python contributions are licensed under [MIT](LICENSE). Bundled libraries and artwork retain their own terms. See [Credits](CREDITS.md), [Provenance](docs/PROVENANCE.md), [Third-party inventory](docs/THIRD-PARTY-INVENTORY.md), and [Qt rebuild notes](docs/REBUILD.md). This private test release has not been cleared for public redistribution.
