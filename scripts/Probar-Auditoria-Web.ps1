$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
& node tests_web/browser_changes.cjs
exit $LASTEXITCODE
