; ============================================================
; KIIP Snipping Tool — Inno Setup Installer Script
; Created by Ashok
;
; Prerequisites:
;   1. Build the app first: build.bat
;   2. Install Inno Setup: https://jrsoftware.org/isinfo.php
;   3. Open this file in Inno Setup Compiler and click Build
;
; Output: installer/KIIP_Snipping_Tool_Setup.exe
; ============================================================

[Setup]
AppName=KIIP Snipping Tool
AppVersion=1.0.0
AppPublisher=Ashok
AppCopyright=Created by Ashok
DefaultDirName={autopf}\KIIP Snipping Tool
DefaultGroupName=KIIP Snipping Tool
OutputDir=installer
OutputBaseFilename=KIIP_Snipping_Tool_Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
; Uncomment if you have an icon:
; SetupIconFile=assets\icon.ico

[Files]
Source: "dist\KIIP Snipping Tool\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{group}\KIIP Snipping Tool"; Filename: "{app}\KIIP Snipping Tool.exe"
Name: "{group}\Uninstall KIIP Snipping Tool"; Filename: "{uninstallexe}"
Name: "{autodesktop}\KIIP Snipping Tool"; Filename: "{app}\KIIP Snipping Tool.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Run]
Filename: "{app}\KIIP Snipping Tool.exe"; Description: "Launch KIIP Snipping Tool"; Flags: nowait postinstall skipifsilent
