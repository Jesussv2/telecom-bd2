$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$reference=Join-Path $root 'referencias\escritorio_original'
$manifest=Join-Path $reference 'SHA256.json'
$archive=$null
if (Test-Path -LiteralPath $manifest) {
    $baseline=Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json
    $sourceRoot=[IO.Path]::GetFullPath((Join-Path $reference 'codigo'))
} else {
    $baseline=Get-Content -LiteralPath (Join-Path $root 'evidencias\desktop_antes_web.json') -Raw | ConvertFrom-Json
    $point=Get-Content -LiteralPath (Join-Path $root 'evidencias\correcciones_fase01\resumen.json') -Raw | ConvertFrom-Json
    $archivePath=Join-Path (Join-Path $root $point.codigo_inicial) 'codigo.zip'
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $archive=[IO.Compression.ZipFile]::OpenRead($archivePath)
}
$results=@()
try {
foreach ($property in $baseline.PSObject.Properties) {
    if ($archive) {
        $entry=$archive.GetEntry($property.Name.Replace('\','/'))
        if(-not $entry){throw ('Falta el archivo original: '+$property.Name)}
        $stream=$entry.Open()
        $origin=$archivePath
    } else {
        $source=[IO.Path]::GetFullPath((Join-Path $sourceRoot $property.Name))
        if (-not $source.StartsWith($sourceRoot+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)) {throw 'Referencia fuera de la carpeta original.'}
        $stream=[IO.File]::OpenRead($source)
        $origin='referencias/escritorio_original/codigo'
    }
    $algorithm=[Security.Cryptography.SHA256]::Create()
    try {$hash=[BitConverter]::ToString($algorithm.ComputeHash($stream)).Replace('-','').ToLowerInvariant()}
    finally {$stream.Dispose();$algorithm.Dispose()}
    $results += [PSCustomObject]@{archivo=$property.Name;sin_cambios=($hash -eq $property.Value);sha256=$hash;origen=$origin}
}
} finally {if ($archive) {$archive.Dispose()}}
New-Item -ItemType Directory -Path (Join-Path $root 'evidencias') -Force | Out-Null
$results | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath (Join-Path $root 'evidencias\desktop_conservado.json') -Encoding UTF8
if (@($results | Where-Object { -not $_.sin_cambios }).Count) { throw 'Un archivo de escritorio no coincide con su copia inicial.' }
Write-Output ('Version original de escritorio conservada en archivo: '+$results.Count+' archivos coinciden con sus huellas SHA256 iniciales. La version activa incorpora las correcciones compartidas.')
