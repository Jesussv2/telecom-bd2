$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
& $WebPython -m unittest discover -s tests_web -v
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $WebPython -m pip check
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& npm --prefix web run build
exit $LASTEXITCODE
