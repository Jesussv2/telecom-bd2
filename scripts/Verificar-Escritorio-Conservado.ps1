$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$baseline=Get-Content -LiteralPath (Join-Path $root 'evidencias\desktop_antes_web.json') -Raw | ConvertFrom-Json
$results=@()
foreach ($property in $baseline.PSObject.Properties) {
    $file=Join-Path $root $property.Name
    $hash=(Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant()
    $results += [PSCustomObject]@{archivo=$property.Name;sin_cambios=($hash -eq $property.Value);sha256=$hash}
}
$results | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath (Join-Path $root 'evidencias\desktop_conservado.json') -Encoding UTF8
if (@($results | Where-Object { -not $_.sin_cambios }).Count) { throw 'Un archivo de escritorio no coincide con su copia inicial.' }
Write-Output ('Version de escritorio conservada: '+$results.Count+' archivos coinciden con sus huellas SHA256 iniciales.')
