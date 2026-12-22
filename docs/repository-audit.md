<h1 align="center">Repository audit and maintenance scope</h1>

This audit reviews the tracked repository baseline at commit `a4d09fa` (v1.0 documentation branding). It does not certify the current public executable or represent the maintainer's private working source.

| Area | Result |
| --- | --- |
| Structure | 389 tracked files, 101 Python source/test/tool files; desktop package `island/`, web prototype `src/`, and shared documentation retained in place. |
| Duplicates | No exact-byte duplicate groups among the 389 tracked files; no tracked EXE, cache folders, IDE metadata, build-output folders or debug logs found in the scan. |
| Python syntax | All tracked Python files parsed successfully before changes. |
| Credentials | Targeted token/private-key/absolute-Windows-path scan found no live credential match. Reviewed hits were the sample environment file, test fixtures that exercise secret filtering, and synthetic CI paths. This is a current-tree scan, not a guarantee over all Git history or all secret formats. |
| Documentation | Earlier filenames, privacy defaults and version scope differed from the current v1.0 release. Corrected current instructions and labelled the historical baseline. |
| Dependency review | Existing Windows constraints, web lockfile and third-party notices preserved. No uncertain dependency removed; runtime/native licensing review is still open. |
| Runtime reliability | Malformed GitHub release asset metadata reproduced a `TypeError`; targeted validation now raises a user-readable error or skips malformed entries while retaining valid ones. No download/install behavior, version or UI changed. A single import formatting issue was fixed without altering import order. |
| Performance | No runtime performance improvement claimed: CPU, memory, DPI, startup, sleep/resume and hardware testing require representative Windows measurements. |

## Validation scope

80 selected platform-independent and mocked tests ran successfully in the review workspace (76 passed; four skipped), including the three malformed-metadata and two documentation-validator tests. Repository-wide Ruff lint passed after an import-only formatting fix. The broader selected baseline suite initially hit two expected Windows-only `winreg` import errors on Linux; those profile tests remain in Windows CI, not disabled. The review also adds regression tests for invalid release metadata and documentation references.

Windows Actions run the full baseline tests and a development build. A CI build is not a reproduction or distribution clearance of the newer installed v1.0 package. The current release remains unsigned; see [Release readiness](RELEASE-READINESS.md).

## Maintenance changes and boundaries

- Add focused guides, community support, roadmap, issue forms, pull request checklist, documentation validator and pinned-action CI.
- Retain the original PNG/GIF gallery, exact green launcher mark and **black runtime UI**. Social-preview and announcement art are documentation-only.
- Preserve source paths, scripts, version numbers, package/release assets, and all third-party terms. Do not rewrite history or claim newer review-branch code was used to make the uploaded EXE.
- No funding metadata is created without a verified funding account. No account settings or automatic release publication are changed.
