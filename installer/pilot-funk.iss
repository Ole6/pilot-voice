; Pilot Funk installer (Inno Setup 6). Built by installer/build.py, which passes VERSION, APPDIR and ROOT.
#ifndef VERSION
  #define VERSION "0.0.0"
#endif
#define AppExe "Pilot Funk.exe"
#define ProjectUrl "https://github.com/Ole6/pilot-funk"

[Setup]
AppId={{F7B9B32B-FD5B-46C5-9838-E84C2D27C05C}
AppName=Pilot Funk
AppVersion={#VERSION}
AppVerName=Pilot Funk {#VERSION}
AppPublisher=Pilot Funk
AppPublisherURL={#ProjectUrl}
AppSupportURL={#ProjectUrl}/issues
AppUpdatesURL={#ProjectUrl}/releases
DefaultDirName={localappdata}\Programs\Pilot Funk
DefaultGroupName=Pilot Funk
DisableProgramGroupPage=yes
; installs for the current user only - no administrator rights needed
PrivilegesRequired=lowest
OutputBaseFilename=PilotFunk-Setup-{#VERSION}
SetupIconFile={#ROOT}\pilotfunk\resources\pilot-funk.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName=Pilot Funk
LicenseFile={#ROOT}\LICENSE
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
AppMutex=Local\PilotFunk.Instance
CloseApplications=yes
VersionInfoVersion={#VERSION}
VersionInfoDescription=Pilot Funk Setup

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"

[CustomMessages]
english.Autostart=Start Pilot Funk with Windows
german.Autostart=Pilot Funk mit Windows starten
english.Options=Options:
german.Options=Optionen:
english.Launch=Start Pilot Funk and open the setup assistant
german.Launch=Pilot Funk starten und den Einrichtungs-Assistenten öffnen

[Tasks]
Name: "autostart"; Description: "{cm:Autostart}"; GroupDescription: "{cm:Options}"
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#APPDIR}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "{#ROOT}\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "{#ROOT}\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Pilot Funk"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"
Name: "{autodesktop}\Pilot Funk"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "Pilot Funk"; ValueData: """{app}\{#AppExe}"" --minimized"; Tasks: autostart

[Run]
Filename: "{app}\{#AppExe}"; Parameters: "--setup"; Description: "{cm:Launch}"; Flags: postinstall nowait skipifsilent

[Code]
// the autostart entry can also be set from inside the program - always remove it on uninstall
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
    RegDeleteValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run', 'Pilot Funk');
end;
