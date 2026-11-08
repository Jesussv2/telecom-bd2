. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
& $WebPython -m scripts.supervisor --folder (Join-Path $RuntimeRoot 'server') --port $WebPort
exit $LASTEXITCODE
