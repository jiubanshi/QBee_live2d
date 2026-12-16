; Inno Setup Script - Compile on Windows with Inno Setup 6 to generate setup.exe
; Supports both characters: Silver Crown (Royalty of the Night) & Pink Demon (Barmaid of the Night)
[Setup]
AppName=Live2D 2.5D Studio
AppVersion=1.0.0
AppPublisher=jiubanshi
DefaultDirName={autopf}\Live2D25DStudio
DefaultGroupName=Live2D 2.5D Studio
OutputDir=dist
OutputBaseFilename=setup
Compression=lzma2
SolidCompression=yes

[Files]
Source: "index.html"; DestDir: "{app}"; Flags: ignoreversion
Source: "start_web.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion isreadme
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\*"; DestDir: "{app}\dist"; Flags: ignoreversion recursesubdirs
Source: "assets\*"; DestDir: "{app}\assets"; Flags: ignoreversion recursesubdirs
Source: "docs\*"; DestDir: "{app}\docs"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{group}\Live2D 2.5D Studio"; Filename: "{app}\start_web.bat"
Name: "{group}\卸载 Live2D 2.5D Studio"; Filename: "{uninstallexe}"
Name: "{commondesktop}\Live2D 2.5D Studio"; Filename: "{app}\start_web.bat"

[Run]
Filename: "{app}\start_web.bat"; Description: "Launch Live2D Studio in Browser"; Flags: nowait postinstall skipifsilent
