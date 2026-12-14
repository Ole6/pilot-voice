; Pilot Funk - Installer (Inno Setup 6). Wird von bauen.py aufgerufen.
#ifndef VERSION
  #define VERSION "1.0.0"
#endif

[Setup]
AppId={{F7B9B32B-FD5B-46C5-9838-E84C2D27C05C}
AppName=Pilot Funk
AppVersion={#VERSION}
AppPublisher=Pilot Funk
DefaultDirName={localappdata}\Programs\Pilot Funk
DefaultGroupName=Pilot Funk
DisableProgramGroupPage=yes
; ohne Administratorrechte - nur die freiwillige VB-Cable-Installation fragt selbst danach
PrivilegesRequired=lowest
OutputDir=ausgabe
OutputBaseFilename=PilotFunk-Setup-{#VERSION}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
LicenseFile=LIZENZ.txt
UninstallDisplayName=Pilot Funk
CloseApplications=yes

[Languages]
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
german.Einrichtung=Pilot Funk Einrichtung (Audiokabel, Geraete, Discord-Hilfe)
english.Einrichtung=Pilot Funk Setup (audio cable, devices, Discord help)
german.Einstellungen=Pilot Funk Einstellungen
english.Einstellungen=Pilot Funk settings
german.Starten=Einrichtungs-Assistent jetzt oeffnen (empfohlen)
english.Starten=Open the setup assistant now (recommended)

[Tasks]
Name: "desktop"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "{#BAU}\de\dist\PilotFunk\*"; DestDir: "{app}"; Languages: german; Flags: recursesubdirs ignoreversion
Source: "{#BAU}\en\dist\PilotFunk\*"; DestDir: "{app}"; Languages: english; Flags: recursesubdirs ignoreversion
; Einstellungen liegen im Benutzerordner und bleiben bei Updates und beim Deinstallieren erhalten
Source: "{#BAU}\de\einstellungen.txt"; DestDir: "{userappdata}\Pilot Funk"; Languages: german; Flags: onlyifdoesntexist uninsneveruninstall
Source: "{#BAU}\en\settings.txt"; DestDir: "{userappdata}\Pilot Funk"; Languages: english; Flags: onlyifdoesntexist uninsneveruninstall
Source: "LIZENZ.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Pilot Funk"; Filename: "{app}\Pilot Funk.exe"; WorkingDir: "{app}"
Name: "{group}\{cm:Einrichtung}"; Filename: "{app}\Pilot Funk Einrichtung.exe"; Parameters: "--sprache {code:Sprache}"; WorkingDir: "{app}"
Name: "{group}\{cm:Einstellungen}"; Filename: "notepad.exe"; Parameters: """{userappdata}\Pilot Funk\{code:EinstDatei}"""
Name: "{autodesktop}\Pilot Funk"; Filename: "{app}\Pilot Funk.exe"; WorkingDir: "{app}"; Tasks: desktop

[Run]
Filename: "{app}\Pilot Funk Einrichtung.exe"; Parameters: "--sprache {code:Sprache}"; Description: "{cm:Starten}"; Flags: postinstall nowait skipifsilent

[UninstallDelete]
Type: files; Name: "{userstartup}\Pilot Funk.lnk"

[Code]
function Sprache(P: String): String;
begin
  if ActiveLanguage = 'german' then Result := 'de' else Result := 'en';
end;

function EinstDatei(P: String): String;
begin
  if ActiveLanguage = 'german' then Result := 'einstellungen.txt' else Result := 'settings.txt';
end;
