; Gera o instalador (Inno Setup 6). Use instalador\montar.ps1, que compila o programa antes.
#define Nome "Kaleria HostServer"
#ifndef Versao
  #error Use instalador\montar.ps1
#endif
; Com /DLeve sai o pacote de atualizacao: so os arquivos deste projeto, sem cliente, servidor, graficos e mapa.
; Com /DSite sai o setup publico: tudo, menos o mapa e os graficos, que o programa baixa na primeira vez.
; Esses dois vao para as Releases do GitHub; o completo, nao.

[Setup]
AppId={{AA61E3EB-EC02-4699-A551-59A94BAB943A}
AppName={#Nome}
AppVersion={#Versao}
VersionInfoVersion={#Versao}
; Instala so para a pessoa, sem pedir administrador
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\Kaleria HostServer
DisableProgramGroupPage=yes
DisableDirPage=yes
DisableReadyPage=yes
DisableWelcomePage=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SourceDir=..
OutputDir=saida
#ifdef Leve
OutputBaseFilename=Kaleria-HostServer-Atualizacao-{#Versao}
#elif defined(Site)
; Sem a versao no nome: o site aponta sempre para o da ultima Release
OutputBaseFilename=Kaleria-HostServer-Setup
#else
OutputBaseFilename=Kaleria HostServer Setup {#Versao}
#endif
SetupIconFile=Kaleria HostServer.ico
UninstallDisplayIcon={app}\Kaleria HostServer.exe
WizardStyle=modern
#ifndef Leve
WizardImageFile=instalador\lateral.bmp
#endif
WizardSmallImageFile=instalador\canto.bmp
Compression=lzma2/max
SolidCompression=yes
; Nunca fecha o jogo a forca: com um mundo aberto, isso perderia o que nao foi salvo
AppMutex=KaleriaAberto
CloseApplications=no

; Escolhe sozinho pelo idioma do Windows; sem portugues, fica em ingles
ShowLanguageDialog=no

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "ptpt"; MessagesFile: "compiler:Languages\Portuguese.isl"

[CustomMessages]
en.Atalho=Create a desktop shortcut
pt.Atalho=Criar atalho na área de trabalho
ptpt.Atalho=Criar atalho no ambiente de trabalho
en.Jogar=Play now
pt.Jogar=Jogar agora
ptpt.Jogar=Jogar agora
en.SoAtualizacao=This is only the update. Install the full Kaleria HostServer first.
pt.SoAtualizacao=Esta é só a atualização. Instale primeiro o Kaleria HostServer completo.
ptpt.SoAtualizacao=Esta é só a atualização. Instale primeiro o Kaleria HostServer completo.

#ifndef Leve
[Tasks]
Name: "atalho"; Description: "{cm:Atalho}"
#endif

[Files]
Source: "Kaleria HostServer.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "Kaleria HostServer.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "nucleo.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "kaleria.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "controle.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "navegador\*"; DestDir: "{app}\navegador"; Excludes: "__pycache__"; Flags: ignoreversion recursesubdirs
Source: "LEIA-ME.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "HOW-TO-PLAY.txt"; DestDir: "{app}"; Flags: ignoreversion
#ifdef Site
  #define SemGraficos ",\data\things\1340"
  #define SemMapa ",\data-otservbr-global\world\otservbr.otbm"
#else
  #define SemGraficos ""
  #define SemMapa ""
#endif
#ifdef Leve
Source: "cliente\init.lua"; DestDir: "{app}\cliente"; Flags: ignoreversion
Source: "cliente\modules\client_hostserver\*"; DestDir: "{app}\cliente\modules\client_hostserver"; Flags: ignoreversion
Source: "cliente\modules\client\client.otmod"; DestDir: "{app}\cliente\modules\client"; Flags: ignoreversion
Source: "cliente\modules\client\client.lua"; DestDir: "{app}\cliente\modules\client"; Flags: ignoreversion
Source: "cliente\modules\client_locales\locales.lua"; DestDir: "{app}\cliente\modules\client_locales"; Flags: ignoreversion
Source: "cliente\modules\client_background\background.otui"; DestDir: "{app}\cliente\modules\client_background"; Flags: ignoreversion
Source: "cliente\mods\client_mods\mods.otmod"; DestDir: "{app}\cliente\mods\client_mods"; Flags: ignoreversion
Source: "cliente\data\styles\30-miniwindow.otui"; DestDir: "{app}\cliente\data\styles"; Flags: ignoreversion
Source: "cliente\data\images\hostserver\*"; DestDir: "{app}\cliente\data\images\hostserver"; Flags: ignoreversion recursesubdirs
Source: "cliente\data\images\clienticon.png"; DestDir: "{app}\cliente\data\images"; Flags: ignoreversion
#else
Source: "cliente\*"; DestDir: "{app}\cliente"; Excludes: "*.log,\data\sounds\1340,\modules\client\sounds,\data\celular{#SemGraficos}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "servidor\*"; DestDir: "{app}\servidor"; Excludes: "*.log,\config.lua{#SemMapa}"; Flags: ignoreversion recursesubdirs createallsubdirs
; As taxas que a pessoa mudou continuam valendo depois de atualizar
Source: "instalador\config.lua"; DestDir: "{app}\servidor"; Flags: onlyifdoesntexist
Source: "runtime\*"; DestDir: "{app}\runtime"; Excludes: "__pycache__"; Flags: ignoreversion recursesubdirs createallsubdirs
#endif

#ifndef Leve
[Icons]
Name: "{autoprograms}\{#Nome}"; Filename: "{app}\Kaleria HostServer.exe"
Name: "{autodesktop}\{#Nome}"; Filename: "{app}\Kaleria HostServer.exe"; Tasks: atalho
#endif

[Run]
Filename: "{app}\Kaleria HostServer.exe"; Description: "{cm:Jogar}"; Flags: postinstall nowait skipifsilent
; Atualizacao pedida pelo botao do jogo: abre de novo no fim
Filename: "{app}\Kaleria HostServer.exe"; Flags: nowait skipifnotsilent; Check: PediuAbrir

[UninstallRun]
Filename: "{app}\Kaleria HostServer.exe"; Parameters: "--desinstalar"; Flags: waituntilterminated; RunOnceId: "Firewall"

[UninstallDelete]
Type: files; Name: "{app}\servidor\data\scripts\creaturescripts\player\kaleria_inicio.lua"
; Baixados pelo programa: o desinstalador nao sabe deles
Type: filesandordirs; Name: "{app}\cliente\data\things"
Type: files; Name: "{app}\servidor\data-otservbr-global\world\otservbr.otbm*"
Type: filesandordirs; Name: "{app}\__pycache__"
Type: filesandordirs; Name: "{app}\navegador\__pycache__"
Type: filesandordirs; Name: "{app}\celular"
Type: filesandordirs; Name: "{app}\cliente\data\celular"
Type: filesandordirs; Name: "{app}\runtime"
Type: filesandordirs; Name: "{app}\atualizacao"
Type: files; Name: "{app}\cliente\otclient.log"
Type: files; Name: "{app}\baixar.log"
; mundos, personagens e jogador.json ficam de proposito: sao o jogo salvo da pessoa

[Code]
const
  Chave = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{AA61E3EB-EC02-4699-A551-59A94BAB943A}_is1';
var
  Terminou: Boolean;

function PediuAbrir: Boolean;
begin
  Result := ExpandConstant('{param:ABRIR|0}') = '1';
end;

function InitializeSetup: Boolean;
var
  I: Integer;
begin
  Result := True;
  if PediuAbrir then
  begin
    { O jogo acabou de mandar atualizar: da tempo de ele fechar }
    I := 0;
    while CheckForMutexes('KaleriaAberto') and (I < 60) do
    begin
      Sleep(500);
      I := I + 1;
    end;
    Sleep(1000);
  end;
#ifdef Leve
  if not RegKeyExists(HKCU, Chave) then
  begin
    MsgBox(CustomMessage('SoAtualizacao'), mbInformation, MB_OK);
    Result := False;
  end;
#endif
end;

procedure CurStepChanged(Etapa: TSetupStep);
begin
  if Etapa = ssDone then
    Terminou := True;
end;

procedure DeinitializeSetup;
var
  Pasta: String;
  R: Integer;
begin
  { Se a atualizacao falhar, a pessoa nao fica sem o jogo na tela }
  if PediuAbrir and not Terminou and RegQueryStringValue(HKCU, Chave, 'InstallLocation', Pasta) then
    Exec(Pasta + 'Kaleria HostServer.exe', '', Pasta, SW_SHOWNORMAL, ewNoWait, R);
end;
