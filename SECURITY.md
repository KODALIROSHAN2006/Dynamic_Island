# Security policy

## Report privately

Use GitHub’s **Security → Report a vulnerability** if available. Otherwise, use a private contact method listed by the [maintainer](https://github.com/KODALIROSHAN2006). If you need to ask for a contact method in an issue, leave out the vulnerability details. Please don’t post them in issues, discussions, or pull requests.

A useful report includes:

- **Affected build:** release version or commit, and the EXE checksum if available.
- **Environment:** Windows version and the relevant app feature or device.
- **Observed behavior and impact:** what happened, what data or capability could be affected, and whether it happens consistently.
- **Safe evidence:** sanitized logs or screenshots made with sample data. Never attach your Windows profile, clipboard history, API keys, session tokens, or unrelated files.

If you think an API key was exposed, revoke it at the provider and create a replacement. Don’t wait for a response before protecting your account.

## Verify your download

The [private v1.0 release](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0) is an **unsigned Windows test build**. Download it only from this repository while signed in with access. From the download folder in PowerShell, run:

```powershell
Get-FileHash -LiteralPath '.\Dynamic Island.exe' -Algorithm SHA256
```

Use the actual filename if your browser saved it differently. Compare the result with the SHA-256 listed in the [Windows verification notes](docs/WINDOWS-QA.md). **If it doesn't match, don't run the file.** A matching checksum confirms the bytes match this release; it is not an independent security audit.

## Scope and expectations

Please report suspected data exposure, unsafe secret handling, unexpected access to local data, and update or download integrity problems privately. For ordinary bugs, see [Contributing](CONTRIBUTING.md). The test release has no promised maintenance window or response deadline. See [Privacy](PRIVACY.md) for how the app stores data and uses external services.
