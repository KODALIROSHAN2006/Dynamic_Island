# Contributing to Dynamic Island

Thanks for helping improve Dynamic Island for Windows. For this private repository, work with the maintainer if you need access. Start with one focused change or one clear test report.

## Report a bug or help test

- Use an issue for ordinary bugs or feature requests. Include the release version, Windows version, what you expected, and what happened.
- For Bluetooth issues, include the device type and say whether the issue happened on connect, disconnect, or both. For music, include the player. For display issues, include scale and monitor count.
- Label simulated checks separately from real-device tests. Remove private data from screenshots and logs.
- Use the [security policy](SECURITY.md) for vulnerabilities or suspected exposure. Do not post those details in a public issue.

## Run the Windows app from source

Use Windows 11 x64 and Python 3.13 x64. From the repository root in PowerShell:

```powershell
py -3.13 -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements.txt -r requirements-dev.txt -c constraints-win64.txt
& $py main.py
```

Run the relevant checks before opening a pull request:

```powershell
& $py -m pip check
& $py -m ruff check island tests tools main.py timer_dev.py build.py
& $py -m mypy island main.py timer_dev.py
& $py -m unittest discover -s tests -t . -q
& $py main.py --smoke-test
```

For UI changes, use sample data and check the affected layouts at 100%, 125%, 150%, and 200% scale where practical. The separate browser companion uses Node 24; its output should stay out of the desktop package.

## Open a pull request

Explain what changed, how you tested it, and which devices or scenarios you could not test. Include a regression test when practical. Keep API keys, profile files, clipboard contents, and locally built executables out of commits and attachments.

Building locally does not clear a binary for distribution. See the [Windows verification notes](docs/WINDOWS-QA.md), [rebuild guide](docs/REBUILD.md), and [credits and licenses](CREDITS.md).
