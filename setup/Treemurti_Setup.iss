; Inno Setup script - makes a normal "Next > Next > Finish" installer (Treemurti_Algo_Setup.exe)
; 1) Run build_exe.bat   2) Install Inno Setup (https://jrsoftware.org/isinfo.php)
; 3) Open this file in Inno Setup and press Compile  (or run build_setup.bat)
[Setup]
AppName=Treemurti Bot
AppVersion=7.0
AppPublisher=Treemurti Traders
DefaultDirName={localappdata}\Treemurti Bot
DefaultGroupName=Treemurti Bot
PrivilegesRequired=lowest
OutputDir=..\installer_output
OutputBaseFilename=Treemurti_Algo_Setup
Compression=lzma2
SolidCompression=yes
DisableProgramGroupPage=yes
DisableDirPage=no
AllowNoIcons=yes
PrivilegesRequiredOverridesAllowed=dialog
UsePreviousAppDir=yes
WizardStyle=modern
UninstallDisplayName=Treemurti Bot

[Tasks]
Name: "desktopicon"; Description: "Create a &Desktop shortcut"; Flags: checkedonce

[Dirs]
Name: "{app}\logs"
Name: "{app}\data"

[Files]
Source: "..\dist\Treemurti_Algo\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion; Excludes: "config.json"
; user config is never overwritten on update / removed on uninstall (it holds your keys)
Source: "..\dist\Treemurti_Algo\config.json"; DestDir: "{app}"; Flags: onlyifdoesntexist uninsneveruninstall

[Icons]
Name: "{group}\Treemurti Bot"; Filename: "{app}\Treemurti_Algo.exe"; WorkingDir: "{app}"
Name: "{group}\Edit config.json"; Filename: "notepad.exe"; Parameters: """{app}\config.json"""
Name: "{group}\Stock Futures (Paper)"; Filename: "{app}\Treemurti_StockFutures.exe"; WorkingDir: "{app}"
Name: "{group}\Stock Futures - Scan only"; Filename: "{app}\Treemurti_StockFutures.exe"; Parameters: "--scan-only"; WorkingDir: "{app}"
Name: "{group}\Stock Futures - Backtest"; Filename: "{app}\Treemurti_StockBacktest.exe"; Parameters: "--days 30"; WorkingDir: "{app}"
Name: "{userdesktop}\Treemurti Bot"; Filename: "{app}\Treemurti_Algo.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "notepad.exe"; Parameters: """{app}\config.json"""; Description: "Open config.json to enter your Dhan keys"; Flags: postinstall nowait skipifsilent
Filename: "{app}\Treemurti_Algo.exe"; Description: "Start Treemurti Bot now"; WorkingDir: "{app}"; Flags: postinstall nowait skipifsilent
