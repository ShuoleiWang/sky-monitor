; Inno Setup script for Sky Monitor (built by scripts/build-windows.ps1, which passes
; /DAppVersion and /DFileVersion from the package).
; Installs per user, no administrator rights needed; optionally starts with Windows.

#if Ver < EncodeVer(6, 3, 0)
  #error Inno Setup 6.3 or later is needed
#endif
#ifndef AppVersion
  #error Give the version: ISCC /DAppVersion=<version> (scripts/build-windows.ps1 reads it from the package)
#endif
#ifndef FileVersion
  #error Give the version as four numbers: ISCC /DFileVersion=<a.b.c.d>
#endif
#ifndef ChineseMessages
  ; Inno Setup 7.0.2 and later carry them; scripts/build-windows.ps1 passes a copy to older versions.
  #define ChineseMessages "compiler:Languages\ChineseSimplified.isl"
#endif
#define AppName "Sky Monitor"
#define Build "..\build"
#define Dist Build + "\sky-monitor-dist\sky-monitor"

[Setup]
AppId={{7C2E0C6A-5C1B-4E0D-9B57-3C4B0E5F1A21}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Sky Monitor contributors
AppPublisherURL=https://github.com/ShuoleiWang/sky-monitor
VersionInfoVersion={#FileVersion}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#Build}
OutputBaseFilename=SkyMonitor-Setup-{#AppVersion}
; LICENSE and the note on the bundled ffmpeg (packaging\license-note.txt), joined by the build script.
LicenseFile={#Build}\license.txt
SetupIconFile={#Dist}\sky-monitor.ico
UninstallDisplayIcon={app}\sky-monitor.ico
Compression=lzma2
SolidCompression=yes
DisableProgramGroupPage=yes
CloseApplications=yes

[Languages]
Name: "chinesesimplified"; MessagesFile: "{#ChineseMessages}"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "autostart"; Description: "开机时自动启动 / Start with Windows"; Flags: checkedonce

[Files]
Source: "{#Dist}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\sky-monitor-tray.exe"
Name: "{group}\{#AppName} 命令行 (console)"; Filename: "{cmd}"; Parameters: "/k ""cd /d ""{app}"" && sky-monitor.exe --help"""
Name: "{userstartup}\{#AppName}"; Filename: "{app}\sky-monitor-tray.exe"; Tasks: autostart

[UninstallDelete]
; The Startup shortcut, also when "sky-monitor autostart" made it rather than this installer.
Type: files; Name: "{userstartup}\{#AppName}.lnk"

[Run]
Filename: "{app}\sky-monitor-tray.exe"; Description: "启动 {#AppName} / Start {#AppName}"; Flags: nowait postinstall skipifsilent
