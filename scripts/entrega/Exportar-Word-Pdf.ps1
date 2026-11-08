$ErrorActionPreference='Stop'
$root=Split-Path (Split-Path $PSScriptRoot)
$inputFile=Join-Path $root 'output\entrega\Informe_implementacion.docx'
$outputFile=Join-Path $root 'output\entrega\Informe_implementacion.pdf'
$word=$null
$document=$null
$owned=$false
try {
    $word=New-Object -ComObject Word.Application
    if ($word.Documents.Count -ne 0) { throw 'La instancia no está vacía; no se modificó ningún documento abierto.' }
    $owned=$true
    $word.Visible=$false
    $word.DisplayAlerts=0
    $word.AutomationSecurity=3
    $document=$word.Documents.Open($inputFile,$false,$true,$false)
    $document.ExportAsFixedFormat($outputFile,17)
    Write-Output ('PDF generado mediante Microsoft Word: '+$outputFile)
} finally {
    if ($document) { $document.Close(0); [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($document) }
    if ($word -and $owned) { $word.Quit(); [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($word) }
}
