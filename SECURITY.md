<h1 align="center">Security Policy</h1>

Thank you for helping keep Dynamic Island for Windows safe. Please report suspected vulnerabilities privately and include only the information needed to reproduce the issue.

## 1. Release status

| Version | Status |
| --- | --- |
| [v1.0](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0) | Public, unsigned Windows test build |
| Next Windows build | Private verification in progress; trusted signing not yet approved |

See the [release-readiness checklist](docs/RELEASE-READINESS.md). No release is guaranteed to be accepted by every antivirus product.

## 2. Report a vulnerability

1. Use **Security → Report a vulnerability** on GitHub if available.
2. Otherwise use a private contact method listed on the [maintainer's profile](https://github.com/KODALIROSHAN2006). If requesting a contact method in an issue, omit all vulnerability details.
3. Include the affected version or commit, Windows version, relevant feature, reproducible behavior, and potential impact.
4. Include sanitized evidence only. Never share API keys, access tokens, personal clipboard entries, Windows profiles, or unrelated files.

If an API key may have been exposed, revoke it at the provider and create a replacement immediately.

## 3. Verify your download

Download only from this project's [official releases](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases). For the existing public v1.0 asset, run this from your download folder:

```powershell
Get-FileHash -LiteralPath '.\Dynamic.Island-v1.0.exe' -Algorithm SHA256
```

Compare the result with the SHA-256 in the [current release-readiness record](docs/RELEASE-READINESS.md). A mismatch means you should not run the file. A matching checksum confirms byte integrity, not independent security approval.

## 4. Respond to antivirus alerts

- Leave a flagged or quarantined file under your security software's control.
- Do not disable protection, add exclusions, or restore a quarantined file to run it.
- Report the detection name, download source, and checksum privately.
- Use the antivirus vendor's official review procedure for suspected false positives.

## 5. Privacy and scope

Report unexpected access to local data, exposure of secrets, or download/update integrity issues privately. See [Privacy](PRIVACY.md) for local storage and network integrations. For ordinary feature requests or bugs, use [Contributing](CONTRIBUTING.md).

This test release does not promise a maintenance window or fixed response deadline.
