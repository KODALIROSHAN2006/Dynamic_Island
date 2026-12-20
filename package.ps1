param([string]$Compiler = 'ISCC.exe', [string]$Python = 'python', [switch]$Existing)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
# This applies even to -Existing; use build.py for local smoke-test builds.
& $Python tools/verify_release.py --check-distribution
if ($LASTEXITCODE -ne 0) { throw 'Public distribution is blocked; see docs/THIRD-PARTY-INVENTORY.md' }
$version = & $Python -c "import island;print(island.__version__)"
if ($LASTEXITCODE -or !$version) { throw 'Missing app version' }
if (!$Existing) {
    & $Python build.py
    if ($LASTEXITCODE) { throw 'Build failed' }
}
$exe = 'dist\DynamicIsland.exe'
& $Python tools/inspect_build.py $exe build/release-inspection.json
if ($LASTEXITCODE) { throw 'Executable inventory inspection failed' }
& $Python tools/test_standalone.py $exe
if ($LASTEXITCODE) { throw 'Isolated startup or notice export failed' }
$check = Start-Process -FilePath (Resolve-Path $exe).Path -ArgumentList '--smoke-test' -WindowStyle Hidden -PassThru
if (!$check.WaitForExit(90000) -or $check.ExitCode -ne 0) { throw 'Desktop smoke test failed' }
& $Compiler /Qp "/DAppVersion=$version" installer.iss
if ($LASTEXITCODE) { throw 'Installer build failed' }
$base = "DynamicIslandPython-$version-windows-x64"
$installer = "$base-setup.exe"
$zip = "dist\$base-portable.zip"
$files = @($exe, 'LICENSE.md','CREDITS.md','LUCIDE-LICENSE.txt','third_party/PYWINRT-LICENSE.md','COPYING-GPL-3.0.txt','PRIVACY.md','README.md')
& $Python tools/portable.py $zip @files
if ($LASTEXITCODE) { throw 'Portable packaging failed' }
$sha = & $Python tools/checksums.py $exe "dist\$installer" $zip
if ($LASTEXITCODE -or !$sha) { throw 'Checksum validation failed' }
@"
PackageIdentifier: KodaliRoshan.WindowsDynamicIsland
PackageVersion: $version
PackageLocale: en-US
Publisher: KodaliRoshan
PackageName: Windows Dynamic Island
License: MIT
ShortDescription: A Windows desktop overlay for music, files and focus timers.
InstallerType: inno
Installers:
  - Architecture: x64
    Scope: user
    InstallerUrl: https://github.com/KODALIROSHAN2006/Dynamic-Island-for-windows/releases/download/v$version/$installer
    InstallerSha256: $sha
ManifestType: singleton
ManifestVersion: 1.6.0
"@ | Set-Content dist\KodaliRoshan.WindowsDynamicIsland.yaml -Encoding ascii
& $Python tools/verify_release.py $version
if ($LASTEXITCODE) { throw 'Release verification failed' }
