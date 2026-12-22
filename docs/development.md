<h1 align="center">Developer guide</h1>
<p align="center"><img src="headers/development.svg" width="350" alt="Building from source"></p>

## Source checkout and scope

Use a dedicated branch. The checked-in desktop baseline targets Windows 11 x64 and Python 3.13. The published v1.0 EXE is a newer locally-built package; see [source availability](../README.md#building-from-source) and [release readiness](RELEASE-READINESS.md). These commands are for the repository baseline and do not create an exact reproduction of that EXE.

### Windows development

From the repository root in PowerShell:

```powershell
py -3.13 -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements.txt -r requirements-dev.txt -c constraints-win64.txt
& $py -m pip check
& $py main.py
```

### Testing and build validation

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
& $py -m unittest discover
& $py -m ruff check island tests tools main.py timer_dev.py build.py
& $py tools/validate_docs.py
& $py build.py
Get-FileHash -LiteralPath '.\dist\DynamicIsland.exe' -Algorithm SHA256
```

The Windows workflow checks dependencies, unit tests and development packaging. It does not publish any release. For formatting an individual file, use `python -m ruff format --check path/to/file.py` and review the diff before applying formatting. Do not globally reformat or relocate files as part of unrelated changes.

### Separate web prototype

The `src/` and `server.ts` projects use their existing `package.json` and lockfile. Read [Deployment](../DEPLOYMENT.md) for its optional server configuration. The desktop user's AI key is entered through the app, not the web server's environment file.

### Security and release review

Do not commit keys, machine-specific settings, clipboard content, locally generated executables or private profiles. Every distributed package needs source-to-binary provenance, dependency and artwork redistribution review, signing and independent runtime testing. See [Contributing](../CONTRIBUTING.md), [Rebuild guide](REBUILD.md) and [Release readiness](RELEASE-READINESS.md).
