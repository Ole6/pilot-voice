; Pilot Voice installer (Inno Setup 6). Built by installer/build.py, which passes VERSION, APPDIR and ROOT.
#ifndef VERSION
  #define VERSION "0.0.0"
#endif
#define AppExe "PilotVoice.exe"
#define ProjectUrl "https://github.com/Ole6/pilot-voice"

[Setup]
AppId={{BC54122B-6027-428D-AFBD-FA453EB48248}
AppName=Pilot Voice
AppVersion={#VERSION}
AppVerName=Pilot Voice {#VERSION}
AppPublisher=Pilot Voice
AppPublisherURL={#ProjectUrl}
AppSupportURL={#ProjectUrl}/issues
AppUpdatesURL={#ProjectUrl}/releases
DefaultDirName={localappdata}\Programs\Pilot Voice
DefaultGroupName=Pilot Voice
DisableProgramGroupPage=yes
; installs for the current user only - no administrator rights needed
PrivilegesRequired=lowest
OutputBaseFilename=PilotVoice-Setup-{#VERSION}
SetupIconFile={#ROOT}\pilotvoice\resources\pilotvoice.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName=Pilot Voice
LicenseFile={#ROOT}\LICENSE
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
AppMutex=Local\PilotVoice.Instance
CloseApplications=yes
VersionInfoVersion={#VERSION}
VersionInfoDescription=Pilot Voice Setup

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"

[CustomMessages]
english.Autostart=Start Pilot Voice with Windows
german.Autostart=Pilot Voice mit Windows starten
english.Options=Options:
german.Options=Optionen:
english.Launch=Start Pilot Voice and open the setup assistant
german.Launch=Pilot Voice starten und den Einrichtungs-Assistenten öffnen

[Tasks]
; offered on the first install only - after that the switch in the app owns autostart, so an update keeps it as it is
Name: "autostart"; Description: "{cm:Autostart}"; GroupDescription: "{cm:Options}"; Check: not IsUpdate
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#APPDIR}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "{#ROOT}\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "{#ROOT}\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Pilot Voice"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"
Name: "{autodesktop}\Pilot Voice"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "Pilot Voice"; ValueData: """{app}\{#AppExe}"" --minimized"; Tasks: autostart

[Run]
Filename: "{app}\{#AppExe}"; Parameters: "--setup"; Description: "{cm:Launch}"; Flags: postinstall nowait skipifsilent

[Code]
// true when Pilot Voice is already installed for this user (this setup updates it)
function IsUpdate: Boolean;
begin
  Result := RegValueExists(HKEY_CURRENT_USER,
    'Software\Microsoft\Windows\CurrentVersion\Uninstall\{BC54122B-6027-428D-AFBD-FA453EB48248}_is1', 'UninstallString');
end;

// the autostart entry can also be set from inside the program - always remove it on uninstall
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
    RegDeleteValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run', 'Pilot Voice');
end;
