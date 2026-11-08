$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
if (-not $env:BD2_PLAYWRIGHT) {
    $env:BD2_PLAYWRIGHT=Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules\playwright'
}
& node tests_web/browser_forms.cjs
exit $LASTEXITCODE
