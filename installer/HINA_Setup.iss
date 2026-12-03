; Inno Setup Script for HINA Desktop AI Pilot (DynamicalStudios Private Limited)
; Build with Inno Setup 6 (`ISCC.exe installer\HINA_Setup.iss`).
;
; Windows SmartScreen Code Signing:
; Once you obtain an Authenticode / Azure Trusted Signing certificate:
;   1. Uncomment the SignTool line below (configured via Inno Setup Tools -> Configure Sign Tools as `signtool`).
;   2. Or run `signtool sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 dist\HINA.exe Output\HINA_Setup.exe`.

#define MyAppName "HINA"
#define MyAppVersion "2.0.0"
#define MyAppPublisher "DynamicalStudios Private Limited"
#define MyAppURL "https://github.com/DynamicalStudios-Pvt-Ltd/HINA"
#define MyAppExeName "HINA.exe"

[Setup]
AppId={{8F54B2A9-4B1E-4D62-A9C1-D749E2A8B201}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}/releases
DefaultDirName={localappdata}\Programs\HINA
DisableProgramGroupPage=yes
LicenseFile=..\LICENSE
OutputDir=..\dist
OutputBaseFilename=HINA_Setup_v{#MyAppVersion}
SetupIconFile=..\ui\app.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern dark
PrivilegesRequired=lowest
; SignTool=signtool sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 $f

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "startupicon"; Description: "Start HINA automatically when Windows starts"; GroupDescription: "Startup:"

[Files]
Source: "..\dist\HINA.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\chrome_extension\*"; DestDir: "{app}\chrome_extension"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\plugins\*"; DestDir: "{app}\plugins"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
Name: "{userstartup}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: startupicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
