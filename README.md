<div align="center">

# Dynamic Island for Windows

**See what’s playing, switch tools, and catch device changes without leaving your window.**

A desktop pill for Windows 11, built by Kodali Roshan with Python and PySide6.

**[Download Dynamic Island.exe](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/download/v1.0/Dynamic.Island.exe)** · [Release notes](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0) · [User guide](docs/USER-GUIDE.md)

<img src="docs/images/v1.0/preview-compact.png" width="300" alt="Compact Dynamic Island pill showing album art, track information, and an equalizer">

[Quick start](#1-download-and-launch) · [Controls](#2-learn-the-controls) · [Feature walkthrough](#3-use-the-app) · [Screenshots & GIFs](#4-explore-the-screen-gallery) · [AI setup](#5-set-up-the-optional-ai-assistant)

</div>

## 1. Download and launch

1. Sign in to GitHub with access to this private repo. Open [v1.0](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0) and download **Dynamic Island.exe** under **Assets**.
2. Quit any older copy of Dynamic Island, then open the EXE on **Windows 11 x64**. No installer, extraction, or separate Python installation is needed.
3. Look for the pill at the top of your screen. Click it to expand, or right-click to open the app menu.

The **Source code (zip)** and **Source code (tar.gz)** downloads are for reading or building the app. They’re not needed to run it.

> **About this build:** v1.0 is an unsigned private test build. It passed startup testing on the development laptop; fresh-PC and full hardware compatibility are not yet verified. Check the executable’s SHA-256 in the [verification notes](docs/WINDOWS-QA.md) before running it.

## 2. Learn the controls

| Gesture | What it does |
| --- | --- |
| **Left-click** | Expand or collapse the current view. |
| **Right-click** | Open the app menu and Settings. |
| **Middle-click** or **hold left-click** | Open Quick Controls. |
| **Scroll on the left half** | Adjust brightness where the display supports it. |
| **Scroll on the right half** | Adjust Windows volume. |

## 3. Use the app

Tools open from the pill’s **right-click menu** unless noted otherwise.

<details open>
<summary><strong>Music and Bluetooth</strong></summary>

1. Start a track in a Windows player or browser that exposes media controls. Click the playing pill to open the player.
2. Play, pause, skip, or seek from the player. Artwork and synced lyrics appear when available. Where supported, the expanded player can adjust the active app’s volume separately from system volume.
3. Connect or disconnect earbuds, a headset, or a speaker through Windows Bluetooth. Dynamic Island shows the device name and matching icon. Battery is shown only when Windows provides it.
4. If a notice doesn’t appear, check whether **Do Not Disturb** is on and whether Windows selected that device as the active audio output.

</details>

<details>
<summary><strong>Clipboard History</strong></summary>

1. Copy text, a link, a file, or an image in Windows. Open **Clipboard History**.
2. Click an item, then paste with **Ctrl+V**. You can also drag a card into an app that accepts that type of content.
3. Use **×** to dismiss a single entry or **Clear all** to empty history. Clearing an entry does not delete its original file.

</details>

<details>
<summary><strong>Timer, Pomodoro, and Study Hub</strong></summary>

1. Open **Timer &amp; Pomodoro**. Pick a preset or custom duration, then select **Start** or **Pomodoro 25/5**.
2. Click the running timer to pause, resume, or stop it. Click the completion notice to dismiss it.
3. Open **Study Hub** to add tasks, notes, reminders, classes, or exams. Use Calendar for dated items or import an iCalendar file. Alerts depend on the app running and your notification settings.

</details>

<details>
<summary><strong>Weather, system status, and QR scanning</strong></summary>

1. In **Weather**, choose your location to see current conditions and the hourly forecast.
2. Open **System Monitor** for CPU and memory usage. The expanded clock can show available battery and audio-device details.
3. Open **Screen QR Code** to scan all displays or a selected region. A decoded result is copied to the clipboard.

</details>

<details>
<summary><strong>Personalize, start at sign-in, or quit</strong></summary>

1. Open **Appearance** to change theme, scale, top spacing, or accent.
2. In **Settings**, adjust notification and fullscreen behavior or enable **Launch at startup**.
3. To close the app completely, choose **Quit Island** in Settings. Reopen the EXE to bring it back.

</details>

### Feature index

| Feature | What you can do |
| --- | --- |
| **Music** | Control supported players, see artwork, and follow synced lyrics when available. |
| **Bluetooth** | See centered device names and matching earbuds, headset, or speaker icons on connection changes. Battery appears when Windows reports it. |
| **Clipboard History** | Reuse recent text, links, files, and screenshots. |
| **Timer & Pomodoro** | Start a countdown or focus session from the pill. |
| **Study Hub** | Organize tasks, notes, reminders, classes, and exams. |
| **Weather & System Monitor** | Check your city’s forecast, CPU, memory, and power status. |
| **Screen QR Code** | Scan a QR code on your screen without reaching for your phone. |
| **AI Assistant** | Ask questions with your own Gemini or OpenRouter key. Use Smart Search matches to jump to relevant app screens. |
| **Appearance & Settings** | Choose a theme, adjust the pill, and set preferences such as Launch at startup. |
| **System pop-ups** | See changes to volume, brightness, charging, network, or playback, and get an alert when a timer ends. |

<a id="screen-gallery"></a>
<a id="pop-up-gallery"></a>

## 4. Explore the screen gallery

Start with the compact pill and small alerts, then move up to Bluetooth pop-ups, expanded controls, and full panels. GIFs sit alongside the screens they show.

### Compact pill and small alerts

<div align="center">
<table>
<tr><th align="center">Idle clock</th><th align="center">Volume</th></tr>
<tr><td align="center"><img src="docs/images/v1.0/preview-idle.png" width="240" alt="Idle clock preview"></td><td align="center"><img src="docs/images/v1.0/preview-volume.png" width="240" alt="Volume preview"></td></tr>
<tr><th align="center">Brightness</th><th align="center">Charging</th></tr>
<tr><td align="center"><img src="docs/images/v1.0/preview-brightness.png" width="240" alt="Brightness preview"></td><td align="center"><img src="docs/images/v1.0/preview-charging.png" width="240" alt="Charging preview"></td></tr>
<tr><th align="center">Network connected</th><th align="center">Timer finished</th></tr>
<tr><td align="center"><img src="docs/images/v1.0/preview-network-connected.png" width="240" alt="Network connected preview"></td><td align="center"><img src="docs/images/v1.0/preview-timer-finished.png" width="240" alt="Timer finished preview"></td></tr>
<tr><th colspan="2" align="center">Now Playing</th></tr>
<tr><td colspan="2" align="center"><img src="docs/images/v1.0/preview-now-playing.png" width="240" alt="Now Playing preview"></td></tr>
</table>
</div>

### Bluetooth pop-ups

<div align="center">
<table>
<tr><th align="center">Bluetooth connected</th><th align="center">Bluetooth disconnected</th></tr>
<tr><td align="center"><img src="docs/images/v1.0/preview-bluetooth-connected.png" width="290" alt="Bluetooth connection pop-up preview"></td><td align="center"><img src="docs/images/v1.0/preview-bluetooth-disconnected.png" width="290" alt="Bluetooth disconnection pop-up preview"></td></tr>
<tr><th align="center">Headset connected</th><th align="center">Headset disconnected</th></tr>
<tr><td align="center"><img src="docs/images/v1.0/preview-headset-connected.png" width="290" alt="Headset connection pop-up with a headphones icon"></td><td align="center"><img src="docs/images/v1.0/preview-headset-disconnected.png" width="290" alt="Headset disconnect pop-up with matching icon"></td></tr>
<tr><th align="center">Speaker connected</th><th align="center">Speaker disconnected</th></tr>
<tr><td align="center"><img src="docs/images/v1.0/preview-speaker-connected.png" width="290" alt="Speaker connection pop-up with a speaker icon"></td><td align="center"><img src="docs/images/v1.0/preview-speaker-disconnected.png" width="290" alt="Speaker disconnect pop-up with matching icon"></td></tr>
<tr><th align="center">Speaker disconnect · GIF</th><th align="center">Earbuds connect · GIF</th></tr>
<tr><td align="center"><img src="docs/images/v1.0/speaker-disconnect-motion.gif" width="290" alt="Speaker disconnect pop-up appearing and dismissing"></td><td align="center"><img src="assets/approved-connected-animation.gif" width="290" alt="Bundled earbuds connection animation"></td></tr>
</table>
</div>

### Expanded controls and tools

<div align="center">
<table>
<tr><th align="center">Clock &amp; connections</th><th align="center">Music player</th></tr>
<tr><td align="center"><img src="docs/images/v1.0/preview-clock.png" width="335" alt="Expanded clock and device status view"></td><td align="center"><img src="docs/images/v1.0/preview-media.png" width="335" alt="Expanded music player with playback controls"></td></tr>
<tr><th align="center">Music player · GIF</th><th align="center">Timer · GIF</th></tr>
<tr><td align="center"><img src="docs/images/v1.0/music.gif" width="335" alt="Music player expansion demo"></td><td align="center"><img src="docs/images/v1.0/timer.gif" width="335" alt="Timer demo"></td></tr>
<tr><th align="center">Quick Controls</th><th align="center">Quick Controls · GIF</th></tr>
<tr><td align="center"><img src="docs/images/v1.0/preview-quick-controls.png" width="335" alt="Quick Controls preview"></td><td align="center"><img src="docs/images/v1.0/quick-controls-motion.gif" width="335" alt="Quick Controls opening from the pill"></td></tr>
<tr><th align="center">Timer &amp; Pomodoro</th><th align="center">App menu</th></tr>
<tr><td align="center"><img src="docs/images/v1.0/preview-timer-setup.png" width="335" alt="Timer & Pomodoro preview"></td><td align="center"><img src="docs/images/v1.0/preview-menu.png" width="335" alt="App menu preview"></td></tr>
<tr><th align="center">Hourly weather</th><th align="center">System Monitor</th></tr>
<tr><td align="center"><img src="docs/images/v1.0/preview-weather.png" width="335" alt="Hourly weather preview"></td><td align="center"><img src="docs/images/v1.0/preview-system-monitor.png" width="335" alt="System Monitor preview"></td></tr>
<tr><th colspan="2" align="center">Screen QR Code</th></tr>
<tr><td colspan="2" align="center"><img src="docs/images/v1.0/preview-screen-qr.png" width="335" alt="Screen QR Code preview"></td></tr>
</table>
</div>

### Full panels

<div align="center">
<table>
<tr><th align="center">Clipboard History</th></tr>
<tr><td align="center"><img src="docs/images/v1.0/preview-clipboard.png" width="440" alt="Clipboard History preview"></td></tr>
<tr><th align="center">Clipboard History · GIF</th></tr>
<tr><td align="center"><img src="docs/images/v1.0/clipboard-motion.gif" width="440" alt="Clipboard History demo"></td></tr>
<tr><th align="center">Appearance</th></tr>
<tr><td align="center"><img src="docs/images/v1.0/preview-appearance.png" width="440" alt="Appearance preview"></td></tr>
<tr><th align="center">Settings</th></tr>
<tr><td align="center"><img src="docs/images/v1.0/preview-settings.png" width="440" alt="Settings preview"></td></tr>
<tr><th align="center">Study Hub</th></tr>
<tr><td align="center"><img src="docs/images/v1.0/preview-study.png" width="440" alt="Study Hub preview"></td></tr>
<tr><th align="center">Study Hub · GIF</th></tr>
<tr><td align="center"><img src="docs/images/v1.0/study-hub-motion.gif" width="440" alt="Study Hub opening with sample tasks"></td></tr>
<tr><th align="center">AI Assistant</th></tr>
<tr><td align="center"><img src="docs/images/v1.0/preview-ai-assistant.png" width="440" alt="AI Assistant preview"></td></tr>
</table>
</div>

*The earbuds GIF is the same asset bundled in the v1.0 EXE. All other previews were rendered from the v1.0 source snapshot in a temporary profile with demo data. They do not record a live device or player.*

## 5. Set up the optional AI Assistant

1. In **Settings → AI Provider**, choose **Gemini** or **OpenRouter**.
2. Save an API key from your own provider account. Select an available model; you only need one provider.
3. Open **AI Assistant** from the menu or Quick Controls and try a prompt. Use Smart Search matches to jump to the relevant app screen.

Direct Gemini requests are text-only in this build. Model availability and quotas depend on the provider.

You only need one provider. No key is included, and you don’t need one for the rest of the app. See [Privacy](PRIVACY.md) for how the app handles settings and external services.

<a id="build-from-source"></a>

## 6. Build from source

On Windows 11 x64 with Python 3.13 x64, open PowerShell in the project folder:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt -c constraints-win64.txt
.\.venv\Scripts\python.exe main.py
```

See [Contributing](CONTRIBUTING.md) for tests and [Rebuild notes](docs/REBUILD.md) for packaging. Report security issues through the [security policy](SECURITY.md).

---

Maintained by [Kodali Roshan](https://github.com/KODALIROSHAN2006), with development assistance from Codex and Claude. [MIT License](LICENSE.md) for original project code · [Credits and third-party notices](CREDITS.md). Not affiliated with Apple.
