<div align="center">

# Dynamic Island for Windows

**See what’s playing, switch tools, and catch device changes without leaving your window.**

A desktop pill for Windows 11, built by Kodali Roshan with Python and PySide6.

**[Download Dynamic Island.exe](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/download/v1.0/Dynamic.Island.exe)** · [Release notes](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0) · [User guide](docs/USER-GUIDE.md)

<a href="#4-explore-the-screen-gallery"><img src="docs/images/v1.0/music-transparent.gif" width="390" alt="Dynamic Island expanding into the music player"></a>

[Quick start](#1-download-and-launch) · [Controls](#2-learn-the-controls) · [Feature walkthrough](#3-use-the-app) · [Screenshots & GIFs](#4-explore-the-screen-gallery) · [AI setup](#5-set-up-the-optional-ai-assistant)

</div>

[Rebuild guide](docs/REBUILD.md) · [Contribute](CONTRIBUTING.md) · [Maintainer](https://github.com/KODALIROSHAN2006)

## 1. Download and launch

1. Open [v1.0](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0) and download **Dynamic Island.exe** under **Assets**.
2. Quit any older copy of Dynamic Island, then open the EXE on **Windows 11 x64**. No installer, extraction, or separate Python installation is needed.
3. Look for the pill at the top of your screen. Click it to expand, or right-click to open the app menu.

The **Source code (zip)** and **Source code (tar.gz)** downloads are for reading or building the app. They’re not needed to run it.

> **About this build:** v1.0 is an unsigned test build. It passed startup testing on the development laptop; fresh-PC and full hardware compatibility are not yet verified. Check the executable’s SHA-256 in the [verification notes](docs/WINDOWS-QA.md) before running it.

<div align="center">

## 2. Learn the controls

<table align="center">
<thead><tr><th>Gesture</th><th>What it does</th></tr></thead>
<tbody>
<tr><td align="left"><strong>Left-click</strong></td><td align="left">Expand or collapse the pill.</td></tr>
<tr><td align="left"><strong>Right-click</strong></td><td align="left">Open the app menu. Choose Settings from there.</td></tr>
<tr><td align="left"><strong>Middle-click</strong> or <strong>hold left-click</strong></td><td align="left">Open Quick Controls directly.</td></tr>
<tr><td align="left"><strong>Scroll over the left half of the pill</strong></td><td align="left">Adjust brightness where the display supports it.</td></tr>
<tr><td align="left"><strong>Scroll over the right half of the pill</strong></td><td align="left">Adjust Windows volume.</td></tr>
</tbody>
</table>

With a mouse wheel, scroll down to raise the level and up to lower it. Touchpad gestures may be reversed by Windows settings.

</div>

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

Previews are ordered from the shortest pill and pop-ups to the tallest panels. Each group uses a consistent display width; GIFs replace stills that show the same view.

<a id="compact-pill-and-small-alerts"></a>
<a id="bluetooth-pop-ups"></a>

### Compact pills and pop-ups

<div align="center">
<table width="100%" align="center">
<tr><td width="50%" align="center"><strong>Volume</strong><br><br><img src="docs/images/v1.0/preview-volume.png" width="74%" alt="Volume preview"></td><td width="50%" align="center"><strong>Brightness</strong><br><br><img src="docs/images/v1.0/preview-brightness.png" width="74%" alt="Brightness preview"></td></tr>
<tr><td width="50%" align="center"><strong>Charging</strong><br><br><img src="docs/images/v1.0/preview-charging.png" width="74%" alt="Charging preview"></td><td width="50%" align="center"><strong>Headset connected</strong><br><br><img src="docs/images/v1.0/preview-headset-connected.png" width="74%" alt="Headset connection pop-up with a headphones icon"></td></tr>
<tr><td width="50%" align="center"><strong>Speaker connected</strong><br><br><img src="docs/images/v1.0/preview-speaker-connected.png" width="74%" alt="Speaker connection pop-up with a speaker icon"></td><td width="50%" align="center"><strong>Network connected</strong><br><br><img src="docs/images/v1.0/preview-network-connected.png" width="74%" alt="Network connected preview"></td></tr>
<tr><td width="50%" align="center"><strong>Earbuds disconnected</strong><br><br><img src="docs/images/v1.0/preview-bluetooth-disconnected.png" width="74%" alt="Bluetooth disconnection pop-up preview"></td><td width="50%" align="center"><strong>Headset disconnected</strong><br><br><img src="docs/images/v1.0/preview-headset-disconnected.png" width="74%" alt="Headset disconnect pop-up with matching icon"></td></tr>
<tr><td width="50%" align="center"><strong>Now Playing</strong><br><br><img src="docs/images/v1.0/preview-now-playing.png" width="74%" alt="Now Playing preview"></td><td width="50%" align="center"><strong>Timer finished</strong><br><br><img src="docs/images/v1.0/preview-timer-finished.png" width="74%" alt="Timer finished preview"></td></tr>
<tr><td width="50%" align="center"><strong>Earbuds connect · GIF</strong><br><br><img src="assets/approved-connected-animation.gif" width="74%" alt="Bundled earbuds connection animation"></td><td width="50%" align="center"><strong>Idle clock</strong><br><br><img src="docs/images/v1.0/preview-idle.png" width="74%" alt="Idle clock preview"></td></tr>
<tr><td colspan="2" align="center"><strong>Speaker disconnect · GIF</strong><br><br><img src="docs/images/v1.0/speaker-disconnect-motion-transparent.gif" width="37%" alt="Speaker disconnect pop-up appearing and dismissing"></td></tr>
</table>
</div>

### Expanded controls and tools

<div align="center">
<table width="100%" align="center">
<tr><td width="50%" align="center"><strong>Timer · GIF</strong><br><br><img src="docs/images/v1.0/timer-transparent.gif" width="84%" alt="Timer demo"></td><td width="50%" align="center"><strong>Clipboard History · GIF</strong><br><br><img src="docs/images/v1.0/clipboard-motion-transparent.gif" width="84%" alt="Clipboard History demo"></td></tr>
<tr><td width="50%" align="center"><strong>Screen QR Code</strong><br><br><img src="docs/images/v1.0/preview-screen-qr.png" width="84%" alt="Screen QR Code preview"></td><td width="50%" align="center"><strong>Clock &amp; connections</strong><br><br><img src="docs/images/v1.0/preview-clock.png" width="84%" alt="Expanded clock and device status view"></td></tr>
<tr><td width="50%" align="center"><strong>Quick Controls · GIF</strong><br><br><img src="docs/images/v1.0/quick-controls-motion-transparent.gif" width="84%" alt="Quick Controls opening from the pill"></td><td width="50%" align="center"><strong>Hourly weather</strong><br><br><img src="docs/images/v1.0/preview-weather.png" width="84%" alt="Hourly weather preview"></td></tr>
<tr><td width="50%" align="center"><strong>System Monitor</strong><br><br><img src="docs/images/v1.0/preview-system-monitor.png" width="84%" alt="System Monitor preview"></td><td width="50%" align="center"><strong>Music player · GIF</strong><br><br><img src="docs/images/v1.0/music-transparent.gif" width="84%" alt="Music player expansion demo"></td></tr>
</table>
</div>

### Full panels

<div align="center">
<table width="100%" align="center">
<tr><td width="50%" align="center"><strong>Study Hub · To Do scrolling</strong><br><br><img src="docs/images/v1.0/study-hub-todo-scroll.gif" width="92%" alt="Study Hub To Do list scrolling through sample tasks"></td><td width="50%" align="center"><strong>AI Assistant</strong><br><br><img src="docs/images/v1.0/preview-ai-assistant.png" width="92%" alt="AI Assistant preview"></td></tr>
<tr><td width="50%" align="center"><strong>Settings</strong><br><br><img src="docs/images/v1.0/preview-settings.png" width="92%" alt="Settings preview"></td><td width="50%" align="center"><strong>Appearance</strong><br><br><img src="docs/images/v1.0/preview-appearance.png" width="92%" alt="Appearance preview"></td></tr>
<tr><td colspan="2" align="center"><strong>App menu</strong><br><br><img src="docs/images/v1.0/preview-menu.png" width="46%" alt="App menu preview"></td></tr>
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

## 7. Contributors

- **[Kodali Roshan](https://github.com/KODALIROSHAN2006)** — project creator and maintainer.
- **Development assistance:** Built with help from OpenAI Codex, ChatGPT (GPT‑6.3 Astra), and dot.

Want to help? Start with the [contribution guide](CONTRIBUTING.md). See [Credits and third-party notices](CREDITS.md) for design references and library attribution.

[MIT License](LICENSE.md) for original project code. Not affiliated with Apple.
