<a id="top"></a>

<div align="center">

# Dynamic Island for Windows

<img src="https://raw.githubusercontent.com/KODALIROSHAN2006/Dynamic_Island/fd1bffb6990c8391d30c2dbf3904c81d5073c1db/docs/branding/hero-banner.gif" width="1100" alt="Dynamic Island for Windows: original clock with opt-in privacy indicators, media player, Bluetooth notification, hourglass countdown and charging displays in a full-colour rendered presentation">

[Static hero image](docs/branding/hero-banner.png)

Music, notifications, system controls and productivity tools together in one interactive space on your Windows desktop.

<a href="https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/download/v1.0/Dynamic.Island.v1.0.exe"><img src="docs/buttons/download.svg" width="270" alt="Download for Windows"></a>

**Windows 11 x64 · Unsigned v1.0 test build**

<a href="https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0"><img src="docs/buttons/release.svg" width="166" alt="Latest release"></a>
<a href="#feature-showcase"><img src="docs/buttons/features.svg" width="172" alt="Explore features"></a>
<a href="https://github.com/KODALIROSHAN2006/Dynamic_Island/issues"><img src="docs/buttons/issue.svg" width="164" alt="Report an issue"></a>

[![Latest version](https://img.shields.io/github/v/release/KODALIROSHAN2006/Dynamic_Island?style=flat-square&color=4589FF)](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0)
[![Release downloads](https://img.shields.io/github/downloads/KODALIROSHAN2006/Dynamic_Island/total?style=flat-square&color=3FB950)](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases)
[![Stars](https://img.shields.io/github/stars/KODALIROSHAN2006/Dynamic_Island?style=flat-square&color=8957E5)](https://github.com/KODALIROSHAN2006/Dynamic_Island/stargazers)
[![Windows 11](https://img.shields.io/badge/Windows_11-x64-4589FF?style=flat-square)](#system-requirements)
[![License](https://img.shields.io/badge/License-Apache_2.0-8957E5?style=flat-square)](#license-and-credits)

[Overview](#application-preview) · [Features](#key-features) · [Download](#download-and-installation) · [Showcase](#feature-showcase) · [Controls](#learn-the-controls) · [Development](#building-from-source) · [FAQ](#troubleshooting)

<sub>Animated product composition made from verified v1.0 app renders with synthetic data. Not a live screen recording.</sub>

</div>

<a id="application-preview"></a>
<h2 align="center"><img src="docs/headers/overview.svg" width="350" alt="Application preview"></h2>

<div align="center">
<img src="docs/showcase/desktop-comparison.png" width="1100" alt="Illustrative before and after desktop mockups with identical original abstract wallpaper; the second shows the actual Dynamic Island clock pill">
<p><sub>Illustrative desktop comparison. Actual app UI composited onto an original Windows-inspired backdrop.</sub></p>
</div>

<details>
<summary><strong>Watch the island expand and collapse</strong></summary>

<div align="center">
<img src="docs/animations/desktop-expand-collapse.gif" width="800" alt="Rendered desktop montage transitioning between the actual compact clock and music player">
<p><sub>Illustrative composition using actual app previews; transitions are presentation animation, not a native recording.</sub></p>
</div>

</details>

<a id="key-features"></a>
<h2 align="center"><img src="docs/headers/features.svg" width="350" alt="Key features"></h2>

<table align="center">
<tr><td width="50%" valign="top"><strong>Media &amp; entertainment</strong><br>Playback controls, album artwork, synchronized lyrics when available, equalizer and animated player backgrounds.</td><td width="50%" valign="top"><strong>System controls</strong><br>Volume, supported display brightness, charging status, Bluetooth connection alerts and Quick Controls.</td></tr>
<tr><td width="50%" valign="top"><strong>Productivity</strong><br>Timer, Pomodoro, Clipboard History, weather, Study Hub, system monitor and QR scanning.</td><td width="50%" valign="top"><strong>Optional AI</strong><br>Gemini, Groq and OpenRouter, using your own provider key, with text and user-triggered voice input.</td></tr>
<tr><td width="50%" valign="top"><strong>Privacy</strong><br>Opt-in microphone and camera indicators, optional clipboard capture and separate user credentials.</td><td width="50%" valign="top"><strong>Personalization</strong><br>Light and dark themes, island dimensions, player effects, fullscreen hiding, startup and Do Not Disturb.</td></tr>
</table>

<a id="download-and-installation"></a>
<h2 align="center"><img src="docs/headers/installation.svg" width="350" alt="Download and installation"></h2>

<div align="center">

**[Download Dynamic.Island.v1.0.exe](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/download/v1.0/Dynamic.Island.v1.0.exe)** · [Release notes](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0)

Windows 11 x64 · 160,519,164 bytes (160.5 MB / 153.08 MiB) · unsigned test build

The executable includes the required application files; no separate Python installation or manual extraction is needed.

</div>

> [!IMPORTANT]
> This release is unsigned. Windows or antivirus software may warn about or block it. Do not disable security protections or restore a quarantined file; report the exact warning through the [security policy](SECURITY.md) or [issue tracker](https://github.com/KODALIROSHAN2006/Dynamic_Island/issues).



<div align="center">
<img src="docs/guides/install-steps.svg" width="900" alt="Download, keep the EXE, launch, and personalize">
</div>

### Download and run

1. Open the [v1.0 release](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0) and download **Dynamic.Island.v1.0.exe** from Assets, not a source archive.
2. Quit any older running instance of Dynamic Island.
3. Keep the downloaded portable EXE in a permanent folder and double-click it. No installation wizard or Python is required.
4. Look for the compact island at the top of your screen. Right-click to open its menu.

### First-time configuration

- **Weather:** Open Weather, choose **Set location**, and choose your own city.
- **AI Assistant (optional):** Open **Settings > AI Provider**, then enter your own Gemini, Groq or OpenRouter key.
- **Privacy Indicators and Clipboard History:** Enable either feature only if you want to use it. Both are off by default in this release.
- **Startup:** Use **Settings > Launch at startup** to control whether the app opens at Windows sign-in.

### Updates and removal

- **Update:** In Settings, open Software Update and choose Check Again. Automatic full-package installation is not yet verified; use the [official release instructions](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0) when a new version is available.
- **Uninstall:** Turn off Launch at Startup and select Quit Island. Remove the portable EXE. Saved preferences and credentials are not automatically deleted.
- **Reinstall:** Quit Island and disable Launch at Startup before removing the portable executable. Deleting the executable does not remove saved app settings or Windows Credential Manager entries.

<a id="feature-showcase"></a>
<h2 align="center"><img src="docs/headers/gallery.svg" width="350" alt="Feature showcase"></h2>

<div align="center">

Eight focused experiences, one island. Every card is composed from the verified v1.0 application renders, retaining the original interface and proportions.

</div>

<table align="center">
<tr><td width="50%" align="center" valign="top"><img src="docs/showcase/music.png" width="415" alt="Your music. Always within reach. Playback, artwork, equalizer and available synchronized lyrics."></td><td width="50%" align="center" valign="top"><img src="docs/showcase/bluetooth.png" width="415" alt="Connected in an instant. Actual headset connected and disconnected popups."></td></tr>
<tr><td width="50%" align="center" valign="top"><img src="docs/showcase/timer.png" width="415" alt="Stay focused. Every second counts. Original hourglass at two distinct countdown states."></td><td width="50%" align="center" valign="top"><img src="docs/showcase/controls.png" width="415" alt="Control without interruption. System volume, brightness and Quick Controls."></td></tr>
<tr><td width="50%" align="center" valign="top"><img src="docs/showcase/weather.png" width="415" alt="Know what’s ahead. Actual weather interface using a sample city."></td><td width="50%" align="center" valign="top"><img src="docs/showcase/ai.png" width="415" alt="Intelligence at your fingertips. Actual AI Assistant and provider settings."></td></tr>
<tr><td width="50%" align="center" valign="top"><img src="docs/showcase/privacy.png" width="415" alt="Your privacy. Your control. Actual microphone and camera dots and privacy settings."></td><td width="50%" align="center" valign="top"><img src="docs/showcase/personalization.png" width="415" alt="Make it yours. Actual appearance settings."></td></tr>
</table>

<details>
<summary><strong>Explore the complete gallery — original screens and animations</strong></summary>

The unmodified screenshots and GIFs below use synthetic demo data. Timers are accelerated in the demonstrations. No personal clipboard, API keys, or live recordings are shown.

<div align="center">

<img src="docs/images/current-v1.0/music-falling-stars.gif" width="500" alt="Original music player render with animated Falling Stars, artwork and synchronized lyrics">

</div>

<a id="compact-island"></a>
<h3 align="center">01 · Compact island</h3>

<table align="center">
<tr>
<td width="33%" align="center" valign="top">
<strong>Clock</strong><br><br>
<img src="docs/images/current-v1.0/Idle.png" width="175" alt="Compact time pill"><br><br>
Time at a glance.
</td>
<td width="33%" align="center" valign="top">
<strong>Timer &amp; Pomodoro</strong><br><br>
<img src="docs/images/current-v1.0/Timer-Current.gif" width="175" alt="Gold hourglass timer countdown"><br><br>
Gold sand drains proportionally to time remaining; the outer ring turns red in the last five seconds.
</td>
<td width="33%" align="center" valign="top">
<strong>Privacy indicators</strong><br><br>
<img src="docs/images/current-v1.0/privacy.gif" width="150" alt="Compact clock with red microphone and green camera dots"><br><br>
Red = microphone; green = camera. Enable in Settings.
</td>
</tr>
<tr>
<td width="33%" align="center" valign="top">
<strong>Volume</strong><br><br>
<img src="docs/images/current-v1.0/Volume.png" width="235" alt="System volume popup"><br><br>
Scroll on the right half.
</td>
<td width="33%" align="center" valign="top">
<strong>Brightness</strong><br><br>
<img src="docs/images/current-v1.0/Brightness.png" width="235" alt="Display brightness popup"><br><br>
Scroll on the left half on supported displays.
</td>
<td width="33%" align="center" valign="top">
<strong>Charging</strong><br><br>
<img src="docs/images/current-v1.0/Charging-Current.png" width="235" alt="Battery charging popup"><br><br>
Shows battery status reported by Windows.
</td>
</tr>
</table>

<a id="bluetooth-experience"></a>
<h3 align="center">02 · Bluetooth experience</h3>

<table align="center">
<tr>
<td width="50%" align="center" valign="top">
<strong>Device connected</strong><br><br>
<img src="docs/images/current-v1.0/Headset.png" width="315" alt="Headset connection notification with device name"><br><br>
See the device name and battery level where supported.
</td>
<td width="50%" align="center" valign="top">
<strong>Device disconnected</strong><br><br>
<img src="docs/images/current-v1.0/Disconnected.png" width="315" alt="Headset disconnected notification"><br><br>
Matching device artwork on disconnect.
</td>
</tr>
</table>

<a id="system-tools"></a>
<h3 align="center">03 · Quick Controls and system tools</h3>

<table align="center">
<tr>
<td width="50%" align="center" valign="top">
<strong>Quick Controls</strong><br><br>
<img src="docs/images/current-v1.0/quick.gif" width="325" alt="Expanded quick controls with media and system controls"><br><br>
Middle-click for playback and system controls.
</td>
<td width="50%" align="center" valign="top">
<strong>System Monitor</strong><br><br>
<img src="docs/images/current-v1.0/Resources-Demo.png" width="325" alt="System monitor with synthetic CPU and memory readings"><br><br>
Monitor CPU and memory usage at a glance.
</td>
</tr>
<tr>
<td width="50%" align="center" valign="top">
<strong>Weather</strong><br><br>
<img src="docs/images/current-v1.0/Weather.png" width="325" alt="Weather panel with Vijayawada as a demonstration location"><br><br>
Current conditions and hourly forecast for your selected city.
</td>
<td width="50%" align="center" valign="top">
<strong>Scan QR Code</strong><br><br>
<img src="docs/images/current-v1.0/Qr.png" width="325" alt="QR scanner showing all screens and select area options"><br><br>
Scan your displays or a selected area.
</td>
</tr>
</table>

<a id="ai-and-productivity"></a>
<h3 align="center">04 · AI and productivity</h3>

<table align="center">
<tr>
<td width="50%" align="center" valign="top">
<strong>AI Assistant</strong><br><br>
<img src="docs/images/current-v1.0/AiSearch.png" width="360" alt="AI Assistant search box"><br><br>
Ask a question with text or user-triggered voice input.
</td>
<td width="50%" align="center" valign="top">
<strong>AI Providers</strong><br><br>
<img src="docs/images/current-v1.0/AiSettings.png" width="220" alt="AI provider configuration with available providers"><br><br>
Choose Gemini, Groq or OpenRouter.
</td>
</tr>
<tr>
<td width="50%" align="center" valign="top">
<strong>Clipboard History</strong><br><br>
<img src="docs/images/current-v1.0/Clipboard-Polished.png" width="330" alt="Clipboard History grid with sample text, files, URLs and image cards"><br><br>
Store recent copies in a compact grid; select a card to copy again, remove entries individually, or clear all. Opt in first.
</td>
<td width="50%" align="center" valign="top">
<strong>Study Hub</strong><br><br>
<img src="docs/images/current-v1.0/StudyHub.png" width="330" alt="Study Hub with tasks, notes, reminders and calendar"><br><br>
Organize tasks, notes, reminders and calendar items.
</td>
</tr>
</table>

<a id="appearance-and-settings"></a>
<h3 align="center">05 · Appearance and settings</h3>

<details>
<summary><strong>Explore the appearance, preferences and application menu</strong></summary>

<table align="center">
<tr>
<td width="33%" align="center" valign="top">
<strong>Appearance</strong><br><br>
<img src="docs/images/current-v1.0/Look-FallingStars.png" width="204" alt="Appearance settings displaying theme, size, equalizer and animated background"><br><br>
Customize theme, size, player and accent.
</td>
<td width="33%" align="center" valign="top">
<strong>Settings</strong><br><br>
<img src="docs/images/current-v1.0/SettingsPrivacy.png" width="245" alt="Settings showing privacy indicator toggle and startup options"><br><br>
Configure fullscreen, privacy, startup and updates.
</td>
<td width="33%" align="center" valign="top">
<strong>App menu</strong><br><br>
<img src="docs/images/current-v1.0/Menu.png" width="162" alt="Main menu with nine distinct feature shortcuts"><br><br>
Right-click to access your tools.
</td>
</tr>
</table>

</details>

</details>

<a id="learn-the-controls"></a>
<h2 align="center"><img src="docs/headers/controls.svg" width="350" alt="Learn the controls"></h2>

<div align="center">
<img src="docs/guides/controls.svg" width="900" alt="Mouse illustration: left-click expands, right-click opens menu, middle-click opens Quick Controls, scroll left for brightness, right for volume">
</div>

<table align="center">
<tr><th align="center">Action</th><th align="center">Function</th></tr>
<tr><td align="center">Left-click</td><td align="center">Expand or collapse the current island</td></tr>
<tr><td align="center">Right-click</td><td align="center">Open the application menu and Settings</td></tr>
<tr><td align="center">Middle-click</td><td align="center">Open Quick Controls</td></tr>
<tr><td align="center">Scroll on the left half</td><td align="center">Adjust brightness on supported displays</td></tr>
<tr><td align="center">Scroll on the right half</td><td align="center">Adjust Windows system volume</td></tr>
</table>

<div align="center">

<sub>Media controls and brightness depend on the capabilities Windows and your active device expose.</sub>

</div>

<a id="personalization"></a>
<h2 align="center"><img src="docs/headers/personalization.svg" width="350" alt="Personalization"></h2>

Open **Appearance** to choose Auto, Light or Dark themes, island size, top gap, equalizer, lyric transition, progress style, player background and accent color. Background options include Falling Stars, Rising Embers and Nebula Haze.

In **Settings**, configure fullscreen hiding, Do Not Disturb, startup and the optional privacy indicators.

<a id="ai-integration"></a>
<h2 align="center">AI integration</h2>

AI is optional. Select Gemini, Groq or OpenRouter in **Settings > AI Provider** and enter your own key. Available models and free-tier limits depend on the chosen provider. Your selected provider processes your submitted prompts and conversation when AI is used. Voice input is user-triggered. You can use the rest of the application without an AI key.

<a id="privacy-and-security"></a>
<h2 align="center"><img src="docs/headers/privacy.svg" width="350" alt="Privacy and security"></h2>

- **Microphone and camera:** When enabled, the red and green dots appear on the compact time pill in response to Windows-reported activity. The indicators do not capture microphone or camera content; detection depends on Windows and hardware.
- **Clipboard History:** Opt-in capture of copied content, with individual deletion and Clear all. Sensitive-content filtering is best effort and is not a guarantee; avoid copying secrets when history is enabled.
- **User data:** The current portable executable starts with a separate release user profile and does not distribute the maintainer's location or API keys. Each user configures their own location and AI keys; the release stores keys in Windows Credential Manager.
- **Online services:** Open-Meteo receives weather search and forecast information, online lyrics may send track metadata to the lyrics service, AI requests go to the selected provider, and update checks contact GitHub.
- **Release status:** The v1.0 executable is unsigned. Local tests and a clean Defender scan do not establish independent antivirus approval. Do not bypass security warnings.

Read [Privacy](PRIVACY.md), [Security](SECURITY.md), [Credits](CREDITS.md) and the [current release notes](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0). The repository's detailed privacy document includes the earlier source baseline; the release notes and this README describe the current packaged installation.

<a id="system-requirements"></a>
<h2 align="center">System requirements</h2>

<table align="center">
<tr><th align="center">Requirement</th><th align="center">Details</th></tr>
<tr><td align="center">Operating system</td><td align="center">Windows 11, x64 (documented test platform)</td></tr>
<tr><td align="center">Python</td><td align="center">Not required for the downloaded executable; Python 3.13 x64 for source development</td></tr>
<tr><td align="center">Internet</td><td align="center">Required for online weather, AI, lyrics and update checks</td></tr>
<tr><td align="center">Hardware support</td><td align="center">Media, Bluetooth, brightness and privacy detection depend on supported devices and Windows APIs</td></tr>
</table>

<a id="building-from-source"></a>
<h2 align="center"><img src="docs/headers/development.svg" width="350" alt="Building from source"></h2>

**Stack:** Python 3.13, PySide6 / Qt, Windows Runtime and Core Audio adapters, PyInstaller. Dependencies are listed in [requirements.txt](requirements.txt) and the [Windows constraints](constraints-win64.txt).

**Source availability:** The [current application-source ZIP](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/download/v1.0/Dynamic-Island-v1.0-source.zip) and [TAR.GZ](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/download/v1.0/Dynamic-Island-v1.0-source.tar.gz) contain the application code, launcher source, build recipes, tests and notices associated with the current v1.0 executable. They are source-only snapshots: unresolved artwork, speech binaries and native dependencies are excluded. GitHub's automatic source archives refer to the original v1.0 tag, and the repository's current development checkout is not an exact source-to-binary reproduction of the latest portable EXE. A complete reproducible build and corresponding-source/relink package are not yet available. The maintainer uploaded the unsigned microphone-fixed candidate while redistribution review remains pending; it is not a cleared distribution build.

<details>
<summary><strong>Development setup and Windows checks (repository baseline)</strong></summary>

From a checkout of the repository on Windows 11 with Python 3.13 x64, the documented development commands are:

```powershell
py -3.13 -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements.txt -c constraints-win64.txt
& $py -m pip check
& $py main.py
```

To run the checks and development build used by the repository's [Windows Actions workflow](.github/workflows/windows.yml):

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
& $py -m unittest discover
& $py build.py
Get-FileHash dist/DynamicIsland.exe -Algorithm SHA256
```

The baseline workflow completed successfully in [run #36](https://github.com/KODALIROSHAN2006/Dynamic_Island/actions/runs/51114579224). These are development instructions for the repository baseline, not instructions for recreating or distributing the exact newer v1.0 portable executable.

| Path | Purpose |
| --- | --- |
| `main.py` | Desktop application entry point |
| `island/` | Application UI, core state, services and Windows adapters |
| `assets/` | Project artwork included in the repository |
| `tests/` | Automated development tests |
| `tools/` | Build, rendering and verification utilities |
| `docs/` | Guides, visual assets and release verification |

Read [Contributing](CONTRIBUTING.md), [Rebuild guide](docs/REBUILD.md), [Third-party inventory](docs/THIRD-PARTY-INVENTORY.md) and [Release readiness](docs/RELEASE-READINESS.md) before rebuilding or distributing anything.

</details>

### Published release verification

- **Asset:** `Dynamic.Island.v1.0.exe` (160,519,164 bytes)
- **SHA-256:** `d60a541cc79ca0c381118e4a0adcc461a8d64abc32ea483ce5bab09878d3b33a`
- **Local verification:** 146 source tests passed; the exact packaged EXE passed synthetic speech, startup and clean-profile checks. The maintainer confirmed live microphone capture in the local Python app; the preceding build was VM-tested, not this new EXE.
- **Not yet verified:** Second-PC compatibility, trusted signing, complete-package automatic installation and redistribution/corresponding-source obligations.

To compare the downloaded file with the published checksum, run this from its download folder:

```powershell
Get-FileHash .\Dynamic.Island.v1.0.exe -Algorithm SHA256
```

The expected SHA-256 above matches the [published asset metadata](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0). A matching hash verifies file identity, not safety or signing status.

<a id="troubleshooting"></a>
<h2 align="center">Troubleshooting</h2>

<details>
<summary><strong>The island does not open or reports an extraction error.</strong></summary>

Quit any older running instance, verify the checksum and use the current v1.0 release. If the error continues, report it exactly, including Windows version. Do not manually delete application data or bypass security protections.

</details>

<details>
<summary><strong>Music controls or synchronized lyrics are missing.</strong></summary>

Start playback in an app or browser that exposes a Windows media session. Confirm the active player and track. Lyrics and player commands depend on supported metadata and available synchronized lyrics.

</details>

<details>
<summary><strong>Brightness or Bluetooth battery information is unavailable.</strong></summary>

Brightness control and battery reporting depend on Windows and the hardware. Use the display's own brightness controls if unsupported, and check the Bluetooth device's Windows connection.

</details>

<details>
<summary><strong>The weather or AI Assistant is not configured.</strong></summary>

Set your own city in Weather. For AI, configure your own provider key in Settings > AI Provider and check provider/model availability or quota. Online services need internet access.

</details>

<details>
<summary><strong>The microphone or camera indicator is missing.</strong></summary>

Enable Privacy Indicators in Settings. The dots only appear on the compact pill when Windows reports the corresponding sensor activity.

</details>

<details>
<summary><strong>The island does not launch at sign-in.</strong></summary>

Check the Launch at startup setting and Windows Startup Apps. If it still fails, report the Windows version and the reproducible steps.

</details>

<details>
<summary><strong>Windows or antivirus blocks the executable.</strong></summary>

This build is unsigned. Leave quarantined files quarantined, do not disable protection, and report the exact warning using the [security policy](SECURITY.md).

</details>

<details>
<summary><strong>Can I update or reinstall the application?</strong></summary>

Follow the [installation and removal instructions](#download-and-installation). The Software Update screen can check GitHub; automatic full-package installation is not yet verified.

</details>

<a id="roadmap"></a>
<h2 align="center">Roadmap</h2>

The [release-readiness record](docs/RELEASE-READINESS.md) tracks the outstanding work. The following items describe current capabilities and remaining checks, not release-date promises.

- [x] Media, system and productivity tools
- [x] Release-profile isolation and revised extraction handling
- [x] Optional compact privacy indicators and duration-proportional hourglass timer
- [ ] Wider real-device testing (startup, browser playback, sensors and resume)
- [ ] Trusted publisher signing and exact automated release-build traceability
- [ ] Verified complete-package updates with rollback
- [ ] Complete third-party redistribution and corresponding-source review

<a id="documentation"></a>
<h2 align="center">Explore the documentation</h2>

<div align="center">

[Installation](docs/installation.md) · [Features](docs/features.md) · [Configuration](docs/configuration.md) · [FAQ](docs/faq.md)

[Architecture](docs/architecture.md) · [Development](docs/development.md) · [Roadmap](ROADMAP.md) · [Support](SUPPORT.md)

[Release readiness](docs/RELEASE-READINESS.md) · [Repository audit](docs/repository-audit.md)

</div>

<a id="contributing"></a>
<h2 align="center"><img src="docs/headers/contributing.svg" width="350" alt="Contributing"></h2>

<div align="center">

Contributions, reproducible Windows bug reports and feature requests are welcome.

[Report a bug](https://github.com/KODALIROSHAN2006/Dynamic_Island/issues/new?template=bug.yml) · [Request a feature](https://github.com/KODALIROSHAN2006/Dynamic_Island/issues/new?template=feature.yml) · [Contributing guide](CONTRIBUTING.md) · [Code of conduct](CODE_OF_CONDUCT.md)

When reporting a problem, include the app version, Windows version, steps to reproduce, and relevant device information. Remove API keys and other private details from logs or screenshots.

</div>

<h2 align="center">Contributors</h2>

<p align="center"><a href="https://github.com/KODALIROSHAN2006"><img src="https://avatars.githubusercontent.com/u/283757636?v=4&amp;s=96" width="48" height="48" alt="Kodali Roshan"></a>&nbsp; <a href="https://github.com/codex"><img src="https://avatars.githubusercontent.com/u/267193182?v=4&amp;s=96" width="48" height="48" alt="Codex"></a>&nbsp; <a href="https://github.com/claude"><img src="https://avatars.githubusercontent.com/u/81847?v=4&amp;s=96" width="48" height="48" alt="Claude"></a>&nbsp; <a href="https://github.com/apps/dependabot"><img src="https://avatars.githubusercontent.com/in/29110?v=4&amp;s=96" width="48" height="48" alt="Dependabot"></a></p>

<a id="license-and-credits"></a>
<h2 align="center">License and credits</h2>

The maintainer's original contributions are licensed under [Apache License 2.0](LICENSE.md), within the scope described in [NOTICE](NOTICE). Earlier MIT grants remain valid and are preserved in the [legacy MIT license](docs/LEGACY-MIT-LICENSE.md). Third-party software and artwork retain their own terms; see [Credits](CREDITS.md), the [third-party inventory](docs/THIRD-PARTY-INVENTORY.md) and [provenance record](docs/PROVENANCE.md).

The earlier Windows WPF DynamicIsland project by [Mihail Kotovski](https://github.com/mihailkotovski/DynamicIsland) served as a behavior and visual reference. The project is not affiliated with Apple. Development assistance: ChatGPT and OpenAI Codex.

---

<div align="center">

<img src="docs/branding/footer.svg" width="1000" alt="Built for Windows. Designed with attention to every detail. Developed by Kodali Roshan.">

**Designed and developed by [Kodali Roshan](https://github.com/KODALIROSHAN2006)**

[Report a bug](https://github.com/KODALIROSHAN2006/Dynamic_Island/issues/new?template=bug.yml) · [Request a feature](https://github.com/KODALIROSHAN2006/Dynamic_Island/issues/new?template=feature.yml) · [Release notes](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0) · [Back to top](#top)

[Star the repository](https://github.com/KODALIROSHAN2006/Dynamic_Island/stargazers) · [Documentation artwork and provenance](docs/branding/ASSET-NOTES.md)

If Dynamic Island earns a place on your desktop, consider starring the project.

</div>
