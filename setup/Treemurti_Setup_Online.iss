[Setup]
AppName=Treemurti Bot
AppVersion=7.0
DefaultDirName={localappdata}\Treemurti Bot
DefaultGroupName=Treemurti Bot
PrivilegesRequired=lowest
OutputDir=..\installer_output
OutputBaseFilename=Treemurti_Setup_Online
Compression=lzma2
SolidCompression=yes
DisableProgramGroupPage=yes

[Tasks]
Name: "desktopicon"; Description: "Create a &Desktop shortcut"; Flags: checkedonce

[Files]
Source: "..\*"; DestDir: "{app}"; Excludes: "venv\*,dist\*,build\*,installer_output\*,logs\*,.git\*,config.json,positions*.json,__pycache__\*"; Flags: recursesubdirs ignoreversion
Source: "..\config.json"; DestDir: "{app}"; Flags: onlyifdoesntexist uninsneveruninstall

[Icons]
Name: "{group}\Treemurti Bot"; Filename: "{app}\Start_App.bat"; WorkingDir: "{app}"
Name: "{group}\Stock Futures (Paper)"; Filename: "{app}\run_stock_futures.bat"; WorkingDir: "{app}"
Name: "{group}\Stock Futures - Scan only"; Filename: "{app}\run_stock_scan_only.bat"; WorkingDir: "{app}"
Name: "{group}\Stock Futures - Backtest"; Filename: "{app}\run_stock_backtest.bat"; WorkingDir: "{app}"
Name: "{userdesktop}\Treemurti Bot"; Filename: "{app}\Start_App.bat"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{cmd}"; Parameters: "/c ""{app}\Install_Online.bat"""; WorkingDir: "{app}"; StatusMsg: "Installing libraries (3-10 minutes)..."; Flags: waituntilterminated
Filename: "notepad.exe"; Parameters: """{app}\config.json"""; Description: "Open config.json to enter your Dhan keys"; Flags: postinstall nowait skipifsilent

[Code]
function OnProgress(const Url, FileName: String; const Progress, ProgressMax: Int64): Boolean;
begin
  Result := True;
end;

function PythonOk: Boolean;
var Code: Integer;
begin
  Result := Exec(ExpandConstant('{cmd}'),
    '/c py -3 -c "import sys;sys.exit(0 if sys.version_info>=(3,10) else 1)"',
    '', SW_HIDE, ewWaitUntilTerminated, Code) and (Code = 0);
end;

procedure CurStepChanged(CurStep: TSetupStep);
var Code: Integer;
begin
  if CurStep = ssPostInstall then
    if not PythonOk then
    begin
      WizardForm.StatusLabel.Caption := 'Downloading Python...';
      DownloadTemporaryFile('https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe',
        'py_setup.exe', '', @OnProgress);
      Exec(ExpandConstant('{tmp}\py_setup.exe'),
        '/quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1 Include_test=0',
        '', SW_SHOW, ewWaitUntilTerminated, Code);
    end;
end;
