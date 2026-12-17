# Compila o programa e gera em "saida" o instalador completo (so para amigos) e o pacote de atualizacao (para o GitHub).
# -SoAtualizacao pula o completo, que demora alguns minutos.
param([switch]$SoAtualizacao, [switch]$Completo)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
New-Item -ItemType Directory -Force saida | Out-Null
if ((Get-Content nucleo.py -Raw) -notmatch '(?m)^VERSAO = "(\d+\.\d+\.\d+)"') { throw 'Nao achei VERSAO em nucleo.py.' }
$versao = $Matches[1]
$info = Join-Path $env:TEMP 'kaleria_versao.cs'
"[assembly: System.Reflection.AssemblyVersion(`"$versao.0`")]`n[assembly: System.Reflection.AssemblyFileVersion(`"$versao.0`")]" | Set-Content $info -Encoding utf8
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /codepage:65001 /target:winexe /platform:x64 /optimize+ '/win32icon:Kaleria HostServer.ico' /r:System.Windows.Forms.dll '/out:Kaleria HostServer.exe' instalador\Kaleria.cs $info
Remove-Item $info
if ($LASTEXITCODE) { throw 'O programa nao compilou.' }
$iscc = "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw 'Instale o Inno Setup 6.' }
# Letra temporaria: o Inno Setup nao aceita caminhos com mais de 260 letras
$letra = [char[]](90..71) | Where-Object { -not (Test-Path "${_}:\") } | Select-Object -First 1
subst "${letra}:" "$PWD"
try {
    & $iscc /Q "/DVersao=$versao" /DLeve "${letra}:\instalador\instalador.iss"; $erro = $LASTEXITCODE
    if (-not $erro -and -not $SoAtualizacao) { & $iscc /Q "/DVersao=$versao" /DSite "${letra}:\instalador\instalador.iss"; $erro = $LASTEXITCODE }
    if (-not $erro -and $Completo) { & $iscc /Q "/DVersao=$versao" "${letra}:\instalador\instalador.iss"; $erro = $LASTEXITCODE }
} finally { subst "${letra}:" /D }
if ($erro) { throw 'O instalador nao foi gerado.' }
Get-ChildItem saida\*.exe | Select-Object Name, Length
