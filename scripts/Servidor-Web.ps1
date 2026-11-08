. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
& $WebPython -m uvicorn web_api.server:create_app --factory --host 127.0.0.1 --port 8770
exit $LASTEXITCODE
