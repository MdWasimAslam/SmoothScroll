[Setup]
AppId={{8D6B4A2E-5A3B-4E19-9F6A-2D8F3B4A1001}
AppName=SmoothScroll
AppVersion=1.0.0
AppPublisher=SmoothScroll Open Source
DefaultDirName={localappdata}\Programs\SmoothScroll
DefaultGroupName=SmoothScroll
AllowNoIcons=yes
LicenseFile=..\LICENSE
OutputDir=..\dist
OutputBaseFilename=SmoothScrollSetup
SetupIconFile=..\assets\logo.ico
UninstallDisplayIcon={app}\smoothscroll.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "startup"; Description: "Launch SmoothScroll at Windows startup"; GroupDescription: "Startup:"

[Files]
Source: "..\dist\smoothscroll.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\SmoothScroll"; Filename: "{app}\smoothscroll.exe"
Name: "{group}\Uninstall SmoothScroll"; Filename: "{uninstallexe}"
Name: "{userdesktop}\SmoothScroll"; Filename: "{app}\smoothscroll.exe"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "SmoothScroll"; ValueData: """{app}\smoothscroll.exe"" --minimized"; Flags: uninsdeletevalue; Tasks: startup

[Run]
Filename: "{app}\smoothscroll.exe"; Description: "{cm:LaunchProgram,SmoothScroll}"; Flags: nowait postinstall skipifsilent
