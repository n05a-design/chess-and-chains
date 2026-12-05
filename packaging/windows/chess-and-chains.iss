; SPDX-License-Identifier: MPL-2.0
; Inno Setup 6 script for the internal Chess & Chains Windows x64 installer (Paket 4.1).
; Built only through packaging/build_native.py, which passes the defines below.
; Unsigned internal build: signing, SmartScreen reputation and publication are
; separate owner gates. The user profile (%LOCALAPPDATA%) is never removed.

#ifndef AppVersion
  #error AppVersion must be defined by packaging/build_native.py
#endif
#ifndef SourceDir
  #error SourceDir must be defined by packaging/build_native.py
#endif
#ifndef OutputDir
  #error OutputDir must be defined by packaging/build_native.py
#endif
#ifndef OutputBaseFilename
  #error OutputBaseFilename must be defined by packaging/build_native.py
#endif
#ifndef RepoRoot
  #error RepoRoot must be defined by packaging/build_native.py
#endif

[Setup]
; Stable AppId: upgrades replace the previous installation in place.
AppId={{974B861D-E860-4C9A-B13B-883D2BE2A6B6}
AppName=Chess & Chains
AppVersion={#AppVersion}
AppVerName=Chess & Chains {#AppVersion}
AppPublisher=n05a-design
AppPublisherURL=https://github.com/n05a-design/chess-and-chains
AppSupportURL=https://github.com/n05a-design/chess-and-chains/issues
DefaultDirName={autopf}\Chess & Chains
DefaultGroupName=Chess & Chains
DisableProgramGroupPage=yes
; Per-user by default (no admin); the dialog allows a per-machine install
; into a read-only Program Files folder, which the app supports.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir={#OutputDir}
OutputBaseFilename={#OutputBaseFilename}
SetupIconFile={#RepoRoot}\assets\branding\icons\chess-and-chains.ico
UninstallDisplayIcon={app}\ChessAndChains.exe
UninstallDisplayName=Chess & Chains
LicenseFile={#RepoRoot}\LICENSE
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
; Upgrades must not mix offline resources of two revisions.
Type: filesandordirs; Name: "{app}\offline"
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Chess & Chains"; Filename: "{app}\ChessAndChains.exe"
Name: "{autodesktop}\Chess & Chains"; Filename: "{app}\ChessAndChains.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\ChessAndChains.exe"; Description: "{cm:LaunchProgram,Chess & Chains}"; Flags: nowait postinstall skipifsilent
