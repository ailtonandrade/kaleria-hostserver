# Compila o programa e gera o instalador em "saida".
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
New-Item -ItemType Directory -Force saida | Out-Null
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /codepage:65001 /target:winexe /platform:x64 /optimize+ '/win32icon:Tibia HostServer.ico' /r:System.Windows.Forms.dll '/out:Tibia HostServer.exe' instalador\TibiaHostServer.cs
if ($LASTEXITCODE) { throw 'O programa nao compilou.' }
$iscc = "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw 'Instale o Inno Setup 6.' }
# Letra temporaria: o Inno Setup nao aceita caminhos com mais de 260 letras
$letra = [char[]](90..71) | Where-Object { -not (Test-Path "${_}:\") } | Select-Object -First 1
subst "${letra}:" "$PWD"
try { & $iscc /Q "${letra}:\instalador\instalador.iss"; $erro = $LASTEXITCODE } finally { subst "${letra}:" /D }
if ($erro) { throw 'O instalador nao foi gerado.' }
Get-ChildItem saida\*.exe | Select-Object Name, Length
