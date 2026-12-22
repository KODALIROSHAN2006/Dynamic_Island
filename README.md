<div align="center">

# Dynamic Island for Windows

**Your desktop, one island away.**

A compact, interactive island for Windows 11. Control music, check system status, manage your day and access your favorite tools without leaving the current app.

[![Download for Windows](https://img.shields.io/badge/Download_for_Windows-v1.0-238636?style=for-the-badge)](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/download/v1.0/Dynamic.Island-v1.0.exe)

[Latest release](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0) | [Screenshots](#screenshots-and-animations) | [Getting started](#getting-started) | [Learn the controls](#learn-the-controls) | [Source code](#source-code-and-verification)

![Windows 11 x64](https://img.shields.io/badge/Windows_11-x64-0078D4) ![Python](https://img.shields.io/badge/Python-3.13-3776AB) ![License](https://img.shields.io/badge/License-Apache_2.0-orange)

<a id="music-amp-lyrics"></a>
<h3 align="center">Music &amp; lyrics</h3>

<img src="docs/images/current-v1.0/music-falling-stars.gif" width="420" alt="Current Dynamic Island music player with Falling Stars animation">

The expanded media player brings artwork, playback controls, available synchronized lyrics, equalizer and Falling Stars animations into one panel. Media controls depend on the active Windows session.

</div>

<a id="getting-started"></a>
<h2 align="center">Getting started</h2>

<div align="center">

**Windows 11 x64** is the documented test platform. No separate Python installation or manual extraction is required for the application download.

</div>

1. Download **[Dynamic Island v1.0.exe](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/download/v1.0/Dynamic.Island-v1.0.exe)** from Releases.
2. Quit any older running instance of Dynamic Island.
3. Open the downloaded application and confirm the per-user installation. It installs the required files and opens the island.
4. Open **Weather > Set location** and select your own city. For AI, open **Settings > AI Provider** and configure your own Gemini, Groq or OpenRouter API key.
5. Enable Privacy Indicators and Clipboard History if desired. Control sign-in startup under Settings.

> [!IMPORTANT]
> This is an unsigned test build. If Windows or antivirus software blocks it, do not disable protection or restore a quarantined file. Report the warning instead.

<a id="screenshots-and-animations"></a>
<h2 align="center">Screenshots and animations</h2>

<div align="center">

Live-style previews are rendered from the current application using synthetic demonstration data. No personal clipboard, location settings, API keys or live recordings are shown. Similar-size visuals are grouped together. Timers are accelerated in demonstrations.

</div>


<a id="01-clock-and-compact-status"></a>
<h3 align="center">01 Clock and compact status</h3>

<table align="center">
<tr><td width="33%" align="center" valign="top"><strong>Clock</strong><br><br><img src="docs/images/current-v1.0/Idle.png" width="175" alt="Clock"><br><br>Time at a glance.</td><td width="33%" align="center" valign="top"><strong>Microphone &amp; camera active</strong><br><br><img src="docs/images/current-v1.0/privacy.gif" width="190" alt="Microphone &amp; camera active"><br><br>Red for microphone; green for camera. Enable in Settings.</td><td width="33%" align="center" valign="top"><strong>Timer &amp; Pomodoro</strong><br><br><img src="docs/images/current-v1.0/Timer-Current.gif" width="225" alt="Timer &amp; Pomodoro"><br><br>Choose a duration or Pomodoro. The gold hourglass drains proportionally to elapsed time, with a red ring in the final five seconds.</td></tr>
<tr><td width="33%" align="center" valign="top"><strong>Volume</strong><br><br><img src="docs/images/current-v1.0/Volume.png" width="235" alt="Volume"><br><br>Scroll on the right half of the pill.</td><td width="33%" align="center" valign="top"><strong>Brightness</strong><br><br><img src="docs/images/current-v1.0/Brightness.png" width="235" alt="Brightness"><br><br>Scroll on the left half on supported displays.</td><td width="33%" align="center" valign="top"><strong>Charging</strong><br><br><img src="docs/images/current-v1.0/Charging-Current.png" width="235" alt="Charging"><br><br>Shows battery state when Windows reports it.</td></tr>
</table>

<a id="02-bluetooth-device-notifications"></a>
<h3 align="center">02 Bluetooth device notifications</h3>

<table align="center">
<tr><td width="50%" align="center"><strong>Headset connected</strong><br><br><img src="docs/images/current-v1.0/Headset.png" width="320" alt="Headset connected"></td><td width="50%" align="center"><strong>Headset disconnected</strong><br><br><img src="docs/images/current-v1.0/Disconnected.png" width="320" alt="Headset disconnected"></td></tr>
</table>

<div align="center">

The matching device icon, name and battery information appear when supported by Windows.

</div>

<a id="03-system-tools"></a>
<h3 align="center">03 System tools</h3>

<table align="center">
<tr><td width="50%" align="center" valign="top"><strong>Quick Controls</strong><br><br><img src="docs/images/current-v1.0/quick.gif" width="330" alt="Quick Controls"><br><br>Middle-click for playback and system controls.</td><td width="50%" align="center" valign="top"><strong>Weather - Vijayawada</strong><br><br><img src="docs/images/current-v1.0/Weather.png" width="330" alt="Weather - Vijayawada"><br><br>Current conditions and hourly forecast for a location you choose.</td></tr>
<tr><td width="50%" align="center" valign="top"><strong>System Monitor</strong><br><br><img src="docs/images/current-v1.0/Resources-Demo.png" width="330" alt="System Monitor"><br><br>CPU and memory usage at a glance (demo readings).</td><td width="50%" align="center" valign="top"><strong>Scan QR Code</strong><br><br><img src="docs/images/current-v1.0/Qr.png" width="330" alt="Scan QR Code"><br><br>Scan all screens or a selected area.</td></tr>
</table>

<a id="04-ai-and-productivity"></a>
<h3 align="center">04 AI and productivity</h3>

<table align="center">
<tr><td width="50%" align="center" valign="top"><strong>AI Assistant</strong><br><br><img src="docs/images/current-v1.0/AiSearch.png" width="330" alt="AI Assistant"><br><br>Ask questions from the island or use voice input; your selected provider processes the response when configured.</td><td width="50%" align="center" valign="top"><strong>AI Providers</strong><br><br><img src="docs/images/current-v1.0/AiSettings.png" width="330" alt="AI Providers"><br><br>Choose Gemini, Groq or OpenRouter with your own key.</td></tr>
<tr><td width="50%" align="center" valign="top"><strong>Clipboard History</strong><br><br><img src="docs/images/current-v1.0/Clipboard-Polished.png" width="360" alt="Clipboard History"><br><br>Keep recent copied text, links, files and images in a compact five-column grid. Select a card to copy it again; remove entries individually or clear the history. Opt in first.</td><td width="50%" align="center" valign="top"><strong>Study Hub</strong><br><br><img src="docs/images/current-v1.0/StudyHub.png" width="330" alt="Study Hub"><br><br>Manage tasks, short notes, reminders and calendar items without switching apps.</td></tr>
</table>

<a id="05-appearance-and-preferences"></a>
<h3 align="center">05 Appearance and preferences</h3>

<table align="center">
<tr><td width="33%" align="center" valign="top"><strong>Appearance</strong><br><br><img src="docs/images/current-v1.0/Look-FallingStars.png" width="235" alt="Appearance"><br><br>Theme, island size, animations and player background.</td><td width="33%" align="center" valign="top"><strong>Settings</strong><br><br><img src="docs/images/current-v1.0/SettingsPrivacy.png" width="235" alt="Settings"><br><br>Control startup, fullscreen hiding, privacy and more.</td><td width="33%" align="center" valign="top"><strong>App menu</strong><br><br><img src="docs/images/current-v1.0/Menu.png" width="235" alt="App menu"><br><br>Right-click the island to open the main menu.</td></tr>
</table>


<a id="learn-the-controls"></a>
<h2 align="center">Learn the controls</h2>

<table align="center">
<tr><th align="center">Action</th><th align="center">Result</th></tr>
<tr><td align="center">Left-click</td><td align="center">Expand or collapse the current pill</td></tr>
<tr><td align="center">Right-click</td><td align="center">Open the app menu and Settings</td></tr>
<tr><td align="center">Middle-click</td><td align="center">Open Quick Controls</td></tr>
<tr><td align="center">Scroll on the left half</td><td align="center">Adjust brightness on supported displays</td></tr>
<tr><td align="center">Scroll on the right half</td><td align="center">Adjust system volume</td></tr>
</table>

<a id="personalize-your-island"></a>
<h3 align="center">Personalize your island</h3>

<div align="center">

Appearance includes theme, island size, top gap, equalizer, lyric transition, progress style and the player background. Choose Falling Stars, Rising Embers or Nebula Haze. In Settings, control sign-in startup, fullscreen hiding, Do Not Disturb and the opt-in privacy indicators.

</div>

<a id="privacy-by-choice"></a>
<h3 align="center">Privacy by choice</h3>

<div align="center">

The compact pill displays red for microphone usage and green for camera usage only when Privacy Indicators is enabled and Windows reports activity. The indicators do not open or record audio or images; detection is best effort. The separate user-triggered voice input operates only when requested. Clipboard History is opt-in. Keys belong to each user, and the app does not distribute the maintainer's location or keys.

</div>

<div align="center">

Read the [privacy notes](PRIVACY.md) and [security policy](SECURITY.md).

</div>

<a id="source-code-and-verification"></a>
<h2 align="center">Source code and verification</h2>

<div align="center">

The current v1.0 test executable is **179,262,683 bytes** with SHA-256:

</div>

`85a6ce53aacda6b7bc811d1ae8cda5cd497f9293a2aed007cf7fd1d0e4a0aa14`

- 123 source tests passed, including timer fractions and pause/resume, privacy settings and compact indicator rendering.
- Packaged extraction, clean-profile and renderer smoke checks passed locally.
- Microsoft Defender completed the exact executable scan with no matching detections. This is not universal antivirus approval.
- Independent device testing, trusted signing, full-package updates and redistribution review remain pending.

<div align="center">

Current application-source snapshots: [ZIP](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/download/v1.0/Dynamic-Island-v1.0-application-source.zip) | [TAR.GZ](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/download/v1.0/Dynamic-Island-v1.0-application-source.tar.gz). These contain application code, launcher code, build recipes, test files and notices; artwork under review and native dependencies are excluded. The auto-generated source archives represent the original v1.0 tag, and the current snapshot is not a complete reproducible build bundle.

</div>

<a id="troubleshooting"></a>
<h2 align="center">Troubleshooting</h2>

<table align="center">
<tr><th align="center">Issue</th><th align="center">What to do</th></tr>
<tr><td align="center">Island does not open</td><td align="center">Quit the older instance, check the release checksum and report the exact error.</td></tr>
<tr><td align="center">No camera or microphone indicator</td><td align="center">Enable Privacy Indicators. Windows and hardware must report usage.</td></tr>
<tr><td align="center">AI is unavailable</td><td align="center">Set your own provider key and check model availability or quota.</td></tr>
<tr><td align="center">No media or lyrics</td><td align="center">Check the active player and track; media metadata and synchronized lyrics depend on support.</td></tr>
<tr><td align="center">Software update</td><td align="center">Check Again can look for releases; automatic installation of the full package is not yet verified. Use official release instructions.</td></tr>
<tr><td align="center">Uninstall or reinstall</td><td align="center">Turn off Launch at Startup and Quit Island. Use Windows Settings &gt; Apps &gt; Installed apps &gt; Dynamic Island &gt; Uninstall. Reinstallation starts with a fresh location and API-key setup.</td></tr>
</table>

<a id="contributing-and-license"></a>
<h2 align="center">Contributing and license</h2>

<div align="center">

Read [Contributing](CONTRIBUTING.md), [Code of Conduct](CODE_OF_CONDUCT.md), [Security](SECURITY.md) and [Credits](CREDITS.md). The maintainer's original contributions are licensed under [Apache License 2.0](LICENSE.md), with earlier MIT grants preserved and separate third-party licenses in their notices. See [NOTICE](NOTICE) and [legacy MIT license](docs/LEGACY-MIT-LICENSE.md).

</div>

<div align="center">

**Created and maintained by [Kodali Roshan](https://github.com/KODALIROSHAN2006)**

Development assistance: ChatGPT and OpenAI Codex.

[Report a bug](https://github.com/KODALIROSHAN2006/Dynamic_Island/issues) | [Release notes](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0)

If the island earns a place on your desktop, consider starring the project.

</div>
