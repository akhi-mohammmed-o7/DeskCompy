; DeskCompy installer for the PyInstaller onedir build.
;
; Build locally:
;   pyinstaller --noconfirm deskcompy.spec
;   "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" /DAppVersion=1.6.1 installer\DeskCompy.iss
;
; The output is dist\DeskCompy-Setup.exe for every version, so the download
; link can stay stable. Installing per user means
; no administrator prompt, and the app's own "Start with Windows" switch keeps
; working because the executable path stays put under LocalAppData.

#define AppName "DeskCompy"
#define AppPublisher "DeskCompy"
#define AppExe "DeskCompy.exe"
#ifndef AppVersion
  #define AppVersion "1.6.1"
#endif

[Setup]
; Stable identity: never change this GUID, or upgrades install twice.
AppId={{8E2C7E2A-3B7E-4E7D-9B7A-5E1F0C2D4A63}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={localappdata}\Programs\DeskCompy
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist
OutputBaseFilename=DeskCompy-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
UninstallDisplayIcon={app}\{#AppExe}
SetupLogging=yes
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "..\dist\DeskCompy\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Launch {#AppName}"; Flags: nowait postinstall skipifsilent

; Settings stay in %APPDATA%\DeskCompy on uninstall, so a reinstall keeps the
; buddy, streak and wardrobe. Delete them by hand to start fresh.
