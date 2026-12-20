#ifndef AppVersion
  #error Supply /DAppVersion from island.__version__
#endif
[Setup]
AppId=DynamicIslandPython
AppName=Windows Dynamic Island
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\DynamicIslandPython
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
OutputDir=dist
OutputBaseFilename=DynamicIslandPython-{#AppVersion}-windows-x64-setup
UninstallDisplayIcon={app}\DynamicIsland.exe
SetupIconFile=assets\island.ico
WizardStyle=modern
Compression=lzma2
DisableProgramGroupPage=yes
DisableWelcomePage=yes
DisableDirPage=yes
DisableReadyPage=yes
AppMutex=Local\DynamicIslandPython.SingleInstance

[Files]
Source: "LUCIDE-LICENSE.txt"; DestDir: "{app}"
Source: "third_party\PYWINRT-LICENSE.md"; DestDir: "{app}"
Source: "dist\DynamicIsland.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "CREDITS.md"; DestDir: "{app}"
Source: "LICENSE.md"; DestDir: "{app}"
Source: "PRIVACY.md"; DestDir: "{app}"
Source: "README.md"; DestDir: "{app}"
Source: "docs\images\*"; DestDir: "{app}\docs\images"
Source: "docs\VERIFICATION.md"; DestDir: "{app}\docs"
Source: "COPYING-GPL-3.0.txt"; DestDir: "{app}"
Source: "COPYING-LGPL-3.0.txt"; DestDir: "{app}"
Source: "docs\THIRD-PARTY-INVENTORY.md"; DestDir: "{app}\docs"
Source: "docs\PROVENANCE.md"; DestDir: "{app}\docs"
Source: "docs\REBUILD.md"; DestDir: "{app}\docs"

[Icons]
Name: "{userprograms}\Windows Dynamic Island"; Filename: "{app}\DynamicIsland.exe"

[Run]
Filename: "{app}\DynamicIsland.exe"; Description: "Launch Windows Dynamic Island"; Flags: nowait postinstall skipifsilent
