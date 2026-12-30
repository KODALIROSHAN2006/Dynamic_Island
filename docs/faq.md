<h1 align="center">Frequently asked questions</h1>

<details>
<summary><strong>Which Windows version can I use?</strong></summary>

Windows 11 x64 is the documented test platform; broader hardware and second-PC compatibility remain under review.

</details>

<details>
<summary><strong>The application will not open, or extraction fails.</strong></summary>

Quit an older instance. Verify you have the current official v1.0 EXE and its [checksum](installation.md#verify-the-download). Report the exact message, Windows version and whether it is a first launch or relaunch. Do not delete profile data or bypass security protections.

</details>

<details>
<summary><strong>Why does the island look different after restarting Windows?</strong></summary>

An older portable EXE may still be configured to launch at sign-in. Quit the running island, then open the official v1.0 executable from its permanent folder. Compare its SHA-256 hash with the [published checksum](installation.md#verify-the-download) if you are unsure which build you are using.

Check the startup shortcut or Windows Startup Apps configuration for the older executable. Also check **Settings > System > Display > Scale** in Windows: display scaling can affect the apparent size of the pill and its text. If the size still looks wrong, report the display scaling percentage, screen resolution and verified build. Keep your existing application settings intact.

</details>

<details>
<summary><strong>Can I run without Python?</strong></summary>

Yes. The portable executable extracts its required files automatically at launch. Python 3.13 is only for desktop source development.

</details>

<details>
<summary><strong>Why are weather, lyrics, or AI unavailable?</strong></summary>

Weather requires your city and an internet connection. Lyrics require supported media metadata and synchronized lyrics availability. AI requires a supported provider, your own key, model availability and quota.

</details>

<details>
<summary><strong>Why does the AI Assistant stay on Thinking for a long time?</strong></summary>

Response time depends on the selected model, provider availability, network connection and usage limits. For a quick comparison, open **Settings > AI Provider**, select an available model manually instead of Auto, and send the same short prompt again. If the manual model is faster, keep it selected while troubleshooting; this does not by itself establish the cause of the delay.

If both modes are slow, check your internet connection and provider quota or service status. When reporting the issue, include the provider, selected model or Auto mode, approximate response time and any error message. Never share API keys or private prompts.

</details>

<details>
<summary><strong>Why does the island stay visible during a fullscreen video?</strong></summary>

Check **Hide in fullscreen** in Settings, then enter the video's actual fullscreen mode rather than just maximizing the browser window. Exit fullscreen to return to normal use.

The current v1.0 candidate includes an embedded YouTube fullscreen-detection correction; the corresponding local source was tested on a DPI-scaled Windows display. Live fullscreen behavior of the exact packaged executable and other browser/hardware combinations remains unverified.

If the issue persists, report the browser and version, Windows version, display scaling, video site, and whether the island stays visible after entering fullscreen or fails to return after leaving it. Do not include private browsing details.

</details>

<details>
<summary><strong>Why is brightness or Bluetooth battery unavailable?</strong></summary>

Windows and the hardware must report those capabilities. Use your display's native controls if brightness cannot be adjusted.

</details>

<details>
<summary><strong>Why do the camera and microphone dots not appear?</strong></summary>

Enable Privacy Indicators in Settings. The dots appear in the small clock pill only when Windows reports activity. Detection is best effort.

</details>

<details>
<summary><strong>Why does Windows or antivirus show a warning?</strong></summary>

The current release is unsigned. Do not bypass warnings or restore quarantined files. Report the warning using the [security policy](../SECURITY.md).

</details>

<details>
<summary><strong>How do I update, uninstall, or reinstall?</strong></summary>

See [Installation](installation.md#updating-and-removal). Automatic full-package installation is not yet verified.

</details>

For other questions, see [Support](../SUPPORT.md) and [the latest release](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0).
