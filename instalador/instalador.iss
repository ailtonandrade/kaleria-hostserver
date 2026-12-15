; Gera o instalador (Inno Setup 6). Use instalador\montar.ps1, que compila o programa antes.
#define Nome "Tibia HostServer"
#define Versao "0.1.0"

[Setup]
AppId={{6B0B8C55-0E0B-4C1B-9B53-3D0A6B8F7E21}
AppName={#Nome}
AppVersion={#Versao}
VersionInfoVersion={#Versao}
; Instala so para a pessoa, sem pedir administrador
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\TibiaHostServer
DisableProgramGroupPage=yes
DisableDirPage=yes
DisableReadyPage=yes
DisableWelcomePage=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SourceDir=..
OutputDir=saida
OutputBaseFilename=Tibia HostServer Setup {#Versao}
SetupIconFile=Tibia HostServer.ico
UninstallDisplayIcon={app}\Tibia HostServer.exe
WizardStyle=modern
WizardImageFile=instalador\lateral.bmp
WizardSmallImageFile=instalador\canto.bmp
Compression=lzma2/max
SolidCompression=yes
; Nunca fecha o jogo a forca: com um mundo aberto, isso perderia o que nao foi salvo
AppMutex=TibiaHostServerAberto
CloseApplications=no

[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "atalho"; Description: "Criar atalho na área de trabalho"

[Files]
Source: "Tibia HostServer.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "Tibia HostServer.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "nucleo.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "tibia_hostserver.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "LEIA-ME.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "cliente\*"; DestDir: "{app}\cliente"; Excludes: "*.log"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "servidor\*"; DestDir: "{app}\servidor"; Excludes: "*.log,\config.lua"; Flags: ignoreversion recursesubdirs createallsubdirs
; As taxas que a pessoa mudou continuam valendo depois de atualizar
Source: "instalador\config.lua"; DestDir: "{app}\servidor"; Flags: onlyifdoesntexist
Source: "runtime\*"; DestDir: "{app}\runtime"; Excludes: "__pycache__"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#Nome}"; Filename: "{app}\Tibia HostServer.exe"
Name: "{autodesktop}\{#Nome}"; Filename: "{app}\Tibia HostServer.exe"; Tasks: atalho

[Run]
Filename: "{app}\Tibia HostServer.exe"; Description: "Jogar agora"; Flags: postinstall nowait skipifsilent

[UninstallRun]
Filename: "{app}\Tibia HostServer.exe"; Parameters: "--desinstalar"; Flags: waituntilterminated; RunOnceId: "Firewall"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\__pycache__"
Type: filesandordirs; Name: "{app}\runtime"
Type: files; Name: "{app}\cliente\otclient.log"
; mundos, personagens e jogador.json ficam de proposito: sao o jogo salvo da pessoa
