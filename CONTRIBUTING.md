<h1 align="center">Contributing to Dynamic Island for Windows</h1>

Thanks for helping improve Dynamic Island for Windows. Contributions, reproducible bug reports, and Windows device testing are welcome. Start with one focused change or one clear test report. The repository is public; the next release candidate is still under private verification.

## 1. Report a bug or help test

- Use an issue for ordinary bugs or feature requests. Include the release version, Windows version, what you expected, and what happened.
- For Bluetooth issues, include the device type and say whether the issue happened on connect, disconnect, or both. For music, include the player. For display issues, include scale and monitor count.
- Label simulated checks separately from real-device tests. Remove private data from screenshots and logs.
- Use the [security policy](SECURITY.md) for vulnerabilities or suspected exposure. Do not post those details in a public issue.

## 2. Run the Windows app from source

See the [architecture](docs/architecture.md) and [developer guide](docs/development.md) for the desktop/web distinction and baseline build scope.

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

For UI changes, use sample data and check the affected layouts at 100%, 125%, 150%, 175%, and 200% scale where practical. The separate browser companion uses Node 24; its output should stay out of the desktop package.

## 3. Before opening a pull request

- **Explain the change.** Give a short before-and-after summary, say which part of the app is affected, and link the issue if there is one.
- **Show what you tested.** List the commands and results. For behavior changes, add a regression test where practical. Record checks you skipped or couldn't run rather than assuming they passed.
- **Check the actual Windows UI.** For UI changes, include a screenshot with sample data. For hardware-dependent changes, identify which audio device, player, or display you tested.
- **Keep the diff focused.** Update relevant docs; avoid unrelated formatting, dependency, or packaging changes. Don't commit API keys, profile files, clipboard contents, or locally built EXEs.

### Browser companion timer check

- [ ] Start a one-minute timer and a separate stopwatch together.
- [ ] Pause JavaScript in browser DevTools for 20 seconds. Resume and verify the countdown catches up within one tick (about 40 seconds left).
- [ ] At one minute on the stopwatch, verify the timer stops and exactly one new **Timer finished** notification appears.

## 4. Commit and merge workflow

- Keep `main` as the only permanent branch. Use a short-lived topic branch for a focused pull request; delete it after resolution, retaining unmerged work until reviewed.
- Group related changes into meaningful [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) such as `docs: redesign README with premium branding and product previews`, `fix(timer): synchronize countdown`, or `chore(deps): update verified dependencies`.
- Validate the complete change before committing or requesting review. Batch minor visual adjustments and avoid unnecessary micro-commits.
- Squash-merge approved pull requests with a descriptive Conventional Commit title. GitHub automatically deletes merged branches. Never force-push or rewrite published history.
- Routine Dependabot version-update PRs are disabled; security alerts and security-update PRs remain enabled. Security updates can temporarily create branches and require compatibility review.

## 5. Documentation and release checks

For documentation changes run `python tools/validate_docs.py`. See [Support](SUPPORT.md) and [Roadmap](ROADMAP.md) for appropriate channels and priorities.

For documentation-only changes, check the links and try any commands you added or changed. Say explicitly if no application behavior changed.

Building locally does not clear a binary for distribution. See the [Windows verification notes](docs/WINDOWS-QA.md), [rebuild guide](docs/REBUILD.md), and [credits and licenses](CREDITS.md).
