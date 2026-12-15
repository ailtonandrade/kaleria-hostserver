; Gera o instalador (Inno Setup 6). Use instalador\montar.ps1, que compila o programa antes.
#define Nome "Kaleria HostServer"
#define Versao "0.2.0"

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
OutputBaseFilename=Kaleria HostServer Setup {#Versao}
SetupIconFile=Kaleria HostServer.ico
UninstallDisplayIcon={app}\Kaleria HostServer.exe
WizardStyle=modern
WizardImageFile=instalador\lateral.bmp
WizardSmallImageFile=instalador\canto.bmp
Compression=lzma2/max
SolidCompression=yes
; Nunca fecha o jogo a forca: com um mundo aberto, isso perderia o que nao foi salvo
AppMutex=KaleriaAberto
CloseApplications=no

[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "atalho"; Description: "Criar atalho na área de trabalho"

[Files]
Source: "Kaleria HostServer.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "Kaleria HostServer.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "nucleo.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "kaleria.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "LEIA-ME.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "cliente\*"; DestDir: "{app}\cliente"; Excludes: "*.log,\data\sounds\1340,\modules\client\sounds"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "servidor\*"; DestDir: "{app}\servidor"; Excludes: "*.log,\config.lua"; Flags: ignoreversion recursesubdirs createallsubdirs
; As taxas que a pessoa mudou continuam valendo depois de atualizar
Source: "instalador\config.lua"; DestDir: "{app}\servidor"; Flags: onlyifdoesntexist
Source: "runtime\*"; DestDir: "{app}\runtime"; Excludes: "__pycache__"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#Nome}"; Filename: "{app}\Kaleria HostServer.exe"
Name: "{autodesktop}\{#Nome}"; Filename: "{app}\Kaleria HostServer.exe"; Tasks: atalho

[Run]
Filename: "{app}\Kaleria HostServer.exe"; Description: "Jogar agora"; Flags: postinstall nowait skipifsilent

[UninstallRun]
Filename: "{app}\Kaleria HostServer.exe"; Parameters: "--desinstalar"; Flags: waituntilterminated; RunOnceId: "Firewall"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\__pycache__"
Type: filesandordirs; Name: "{app}\runtime"
Type: files; Name: "{app}\cliente\otclient.log"
; mundos, personagens e jogador.json ficam de proposito: sao o jogo salvo da pessoa
