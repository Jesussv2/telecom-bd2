$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
if (-not $env:BD2_PLAYWRIGHT) {
    $bundled=Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules\playwright'
    if (-not (Test-Path -LiteralPath $bundled)) { throw 'Indica una instalacion de Playwright con BD2_PLAYWRIGHT.' }
    $env:BD2_PLAYWRIGHT=$bundled
}
& node tests_web/browser.cjs
exit $LASTEXITCODE
