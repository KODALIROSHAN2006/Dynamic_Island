<h1 align="center">Install Dynamic Island v1.0</h1>
<p align="center"><img src="branding/release-v1.0.png" width="900" alt="Version 1.0 unsigned Windows 11 test build"></p>
<p align="center"><a href="https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/download/v1.0/Dynamic.Island-v1.0.exe"><img src="buttons/download.svg" width="270" alt="Download Dynamic Island"></a></p>

**Documented test platform:** Windows 11 x64. The executable is an unsigned test build; Python is not required separately.

## Install

1. Download `Dynamic.Island-v1.0.exe` from the [official v1.0 release](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0).
2. Quit any older running instance.
3. Double-click the application and confirm per-user installation. Required files are extracted locally.
4. Right-click the compact black island at the top of the desktop to open its menu.

## First-time setup

- Weather: open Weather and choose **Set location**.
- AI: enable only if wanted, under Settings > AI Provider, with a user-owned Gemini, Groq or OpenRouter key.
- Privacy Indicators and Clipboard History are optional and off by default in the current packaged release.
- Configure startup in Settings; Windows Startup Apps may also control launch at sign-in.

## Verify the download

| Asset | Value |
| --- | --- |
| Filename | `Dynamic.Island-v1.0.exe` |
| Version | v1.0 |
| Size | 179,262,683 bytes |
| SHA-256 | `85a6ce53aacda6b7bc811d1ae8cda5cd497f9293a2aed007cf7fd1d0e4a0aa14` |
| Signing | Unsigned test build |

In PowerShell, from the download folder:

```powershell
Get-FileHash -LiteralPath '.\Dynamic.Island-v1.0.exe' -Algorithm SHA256
```

A matching hash establishes file identity, not independent safety approval. If Windows or antivirus blocks the download, do not bypass protection. Follow [Security](../SECURITY.md).

## Updating and removal

Use Settings > Software Update to check available releases. Automatic full-package installation is not verified; follow official release instructions. To uninstall, turn off Launch at Startup, choose Quit Island, and use Windows Settings > Apps > Installed apps > Dynamic Island > Uninstall. The uninstaller clears that installation's saved API credentials and location; other profile data is retained. Reinstall starts with its own setup.

Return to the [README](../README.md), [configuration](configuration.md), or [FAQ](faq.md).
