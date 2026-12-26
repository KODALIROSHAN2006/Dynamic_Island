<h1 align="center">Run Dynamic Island v1.0</h1>
<p align="center"><img src="branding/release-v1.0.png" width="900" alt="Version 1.0 unsigned Windows 11 test build"></p>
<p align="center"><a href="https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/download/v1.0/Dynamic.Island.for.Windows.exe"><img src="buttons/download.svg" width="270" alt="Download Dynamic Island"></a></p>

**Documented test platform:** Windows 11 x64. The executable is an unsigned test build; Python is not required separately.

## Download and run

1. Download `Dynamic.Island.for.Windows.exe` from the [official v1.0 release](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0).
2. Quit any older running instance.
3. Keep the portable EXE in a permanent folder and double-click it; it extracts required files automatically. No installer wizard or Python installation is needed.
4. Right-click the compact black island at the top of the desktop to open its menu.

## First-time setup

- Weather: open Weather and choose **Set location**.
- AI: enable only if wanted, under Settings > AI Provider, with a user-owned Gemini, Groq or OpenRouter key.
- Privacy Indicators and Clipboard History can be configured in Settings. Fresh profiles start without saved API keys or a selected location.
- Configure startup in Settings; Windows Startup Apps may also control launch at sign-in.

## Verify the download

| Asset | Value |
| --- | --- |
| Filename | `Dynamic.Island.for.Windows.exe` |
| Version | v1.0 |
| Size | 160,517,781 bytes |
| SHA-256 | `302ea28192f555b3373e19286be9641939a82c324ce4f9c141feb6cb664f1b3b` |
| Signing | Unsigned test build |

In PowerShell, from the download folder:

```powershell
Get-FileHash -LiteralPath '.\Dynamic.Island.for.Windows.exe' -Algorithm SHA256
```

A matching hash establishes file identity, not independent safety approval. If Windows or antivirus blocks the download, do not bypass protection. Follow [Security](../SECURITY.md).

## Updating and removal

Use Settings > Software Update to check available releases. Automatic full-package installation is not verified; follow official release instructions. To remove the portable build, turn off Launch at Startup, choose Quit Island, and remove the EXE. Deleting it does not remove existing settings or Credential Manager entries. Third-party redistribution and corresponding-source/relink review remain pending.

Return to the [README](../README.md), [configuration](configuration.md), or [FAQ](faq.md).
