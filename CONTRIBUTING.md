# Contributing

Start from an updated main branch. Keep changes focused and include a regression test.
For Windows 11 x64, follow the [source setup](README.md#build-from-source), then run
these checks in PowerShell from the repository root.

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m pip check
& $py -m ruff check island tests tools main.py timer_dev.py build.py
& $py -m mypy island main.py timer_dev.py
& $py -m unittest discover -s tests -t . -q
& $py main.py --smoke-test
& $py tools/render.py . build/render --animations
```

Review the affected screens at all four scales. Use synthetic data for screenshots.
For the separate browser companion use Node 24, then run `npm ci`, `npm run lint` and `npm run build -- --outDir build/web`.
Keep Vite output separate from the desktop dist folder.

Record OS, build, test coverage and skipped hardware cases in your pull request.
Never commit profiles, credentials, captured clipboard data or local executables.
The [distribution review](docs/THIRD-PARTY-INVENTORY.md) applies to every public build.
Report sensitive issues through the [security policy](SECURITY.md).
