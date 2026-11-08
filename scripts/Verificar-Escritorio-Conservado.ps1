$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$baseline=Get-Content -LiteralPath (Join-Path $root 'evidencias\desktop_antes_web.json') -Raw | ConvertFrom-Json
$point=Get-Content -LiteralPath (Join-Path $root 'evidencias\correcciones_fase01\resumen.json') -Raw | ConvertFrom-Json
$archivePath=Join-Path (Join-Path $root $point.codigo_inicial) 'codigo.zip'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$archive=[IO.Compression.ZipFile]::OpenRead($archivePath)
$results=@()
try {
foreach ($property in $baseline.PSObject.Properties) {
    $entry=$archive.GetEntry($property.Name.Replace('\','/'))
    if(-not $entry){throw ('Falta el archivo original: '+$property.Name)}
    $stream=$entry.Open();$algorithm=[Security.Cryptography.SHA256]::Create()
    try {$hash=[BitConverter]::ToString($algorithm.ComputeHash($stream)).Replace('-','').ToLowerInvariant()}
    finally {$stream.Dispose();$algorithm.Dispose()}
    $results += [PSCustomObject]@{archivo=$property.Name;sin_cambios=($hash -eq $property.Value);sha256=$hash;origen=$archivePath}
}
} finally {$archive.Dispose()}
$results | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath (Join-Path $root 'evidencias\desktop_conservado.json') -Encoding UTF8
if (@($results | Where-Object { -not $_.sin_cambios }).Count) { throw 'Un archivo de escritorio no coincide con su copia inicial.' }
Write-Output ('Version original de escritorio conservada en archivo: '+$results.Count+' archivos coinciden con sus huellas SHA256 iniciales. La version activa incorpora las correcciones compartidas.')
