#ifndef MyAppVersion
  #error MyAppVersion must be supplied by the packaging script
#endif

#define MyAppName "Unlock Music Desktop"
#define MyAppExeName "UnlockMusicDesktop.exe"
#define MyAppSourceDir "..\dist\UnlockMusicDesktop"

[Setup]
AppId={{5B10D935-9B9F-4F0C-B695-AD6D1A167B1D}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=Unlock Music Desktop
DefaultDirName={localappdata}\Programs\Unlock Music Desktop
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
SetupIconFile=..\app.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
OutputBaseFilename=UnlockMusicDesktop-Setup-windows-x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "{#MyAppSourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: postinstall nowait skipifsilent
