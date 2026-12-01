; Instalador do João RunIt (Inno Setup 6).
; Gerado pelo atualizar-app.cmd: ISCC.exe /DAppVersion=1.8.0 installer\JoaoRunIt.iss
; Instala por usuário (sem senha de administrador) em %LOCALAPPDATA%\Programs\João RunIt.
; Os dados de cada pessoa ficam em %LOCALAPPDATA%\Project Board e não fazem parte do instalador.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#define AppName "João RunIt"
#define AppExe "JoaoRunIt.exe"

[Setup]
; O AppId identifica o app entre versões: nunca altere, senão o Windows o trata como outro programa.
AppId={{6F2B9C1E-4A7D-4E2B-9C3F-1D8A5B7E2F40}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
VersionInfoVersion={#AppVersion}
VersionInfoDescription=Instalador do {#AppName}
AppPublisher=João RunIt
AppPublisherURL=https://github.com/thiaguera44/project-board
AppUpdatesURL=https://github.com/thiaguera44/project-board/releases
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\{#AppName}
DisableDirPage=yes
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
OutputDir=..\dist\instalador
OutputBaseFilename=JoaoRunIt-Setup
SetupIconFile=..\assets\joao-runit.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
WizardStyle=modern
WizardImageFile=..\assets\joao-runit-wizard-large.bmp,..\assets\joao-runit-wizard-large-2x.bmp
WizardSmallImageFile=..\assets\joao-runit-wizard-small.bmp,..\assets\joao-runit-wizard-small-2x.bmp
Compression=lzma2/ultra64
SolidCompression=yes
CloseApplications=yes
RestartApplications=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar um atalho na Área de Trabalho"; GroupDescription: "Atalhos:"

[InstallDelete]
; Remove the previous version's bundled files so nothing stale is left behind (user data lives elsewhere).
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\JoaoRunIt\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
; Runs after an interactive install (checkbox) and also after a silent update, reopening the app.
Filename: "{app}\{#AppExe}"; Description: "Abrir o {#AppName}"; Flags: nowait postinstall

[Code]
function WebView2Installed(): Boolean;
var
  Version: String;
begin
  Result :=
    (RegQueryStringValue(HKLM, 'SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', Version) and (Version <> '') and (Version <> '0.0.0.0')) or
    (RegQueryStringValue(HKCU, 'Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', Version) and (Version <> '') and (Version <> '0.0.0.0')) or
    (RegQueryStringValue(HKLM, 'SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', Version) and (Version <> '') and (Version <> '0.0.0.0'));
end;

function InitializeSetup(): Boolean;
var
  ErrorCode: Integer;
begin
  Result := True;
  if not WebView2Installed() then
  begin
    if SuppressibleMsgBox('O João RunIt precisa do Microsoft Edge WebView2, que não foi encontrado neste computador.' + #13#10#13#10 +
      'Deseja abrir a página da Microsoft para instalá-lo? Depois, execute este instalador novamente.',
      mbConfirmation, MB_YESNO, IDNO) = IDYES then
      ShellExec('open', 'https://go.microsoft.com/fwlink/p/?LinkId=2124703', '', '', SW_SHOWNORMAL, ewNoWait, ErrorCode);
    Result := False;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  DataDir: String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    DataDir := ExpandConstant('{localappdata}\Project Board');
    if DirExists(DataDir) then
      if SuppressibleMsgBox('Deseja apagar também seus dados do João RunIt (projetos, tarefas, horas e a conexão com o Jira)?' + #13#10#13#10 +
        'Escolha "Não" para mantê-los: se você instalar de novo, tudo volta como estava.',
        mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES then
        DelTree(DataDir, True, True, True);
  end;
end;
