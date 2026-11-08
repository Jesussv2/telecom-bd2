param([switch]$Lectura)
$ErrorActionPreference='Stop'
$RuntimeRoot=Join-Path $env:USERPROFILE 'BD2-Tools'
$PythonProject=Join-Path $RuntimeRoot '.venv\Scripts\python.exe'
if(-not(Test-Path -LiteralPath $PythonProject)){throw 'Falta el entorno Python del escritorio.'}
$profilePath=Join-Path $RuntimeRoot 'config\desktop.xml'
if(-not(Test-Path -LiteralPath $profilePath)){throw 'Ejecuta Preparar-Comparacion.cmd antes de abrir el escritorio.'}
$privateProfile=Import-Clixml -LiteralPath $profilePath
$env:TELECOM_DESKTOP_PROFILE=[Net.NetworkCredential]::new('', $privateProfile).Password
$env:TELECOM_READONLY=if($Lectura){'1'}else{'0'}
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
& $PythonProject -m app
exit $LASTEXITCODE
