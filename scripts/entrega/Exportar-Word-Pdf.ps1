param([string]$Carpeta)
$ErrorActionPreference='Stop'
$root=Split-Path (Split-Path $PSScriptRoot)
if(-not $Carpeta){$Carpeta=Join-Path $root 'output\entrega_20261123'}
$inputFile=Join-Path $Carpeta 'Informe_implementacion.docx'
$outputFile=Join-Path $Carpeta 'Informe_implementacion.pdf'
$soffice=Get-Command soffice -ErrorAction SilentlyContinue
if($soffice){
    & $soffice.Source --headless --convert-to pdf --outdir $Carpeta $inputFile
    if($LASTEXITCODE -eq 0 -and (Test-Path -LiteralPath $outputFile)){
        Write-Output ('PDF generado mediante LibreOffice: '+$outputFile)
        exit 0
    }
}
$word=$null
$document=$null
$owned=$false
$tmpBase=Join-Path $env:TEMP ('telecom_word_' + [guid]::NewGuid().ToString('N'))
$tmpDoc=$tmpBase + '.docx'
$tmpPdf=$tmpBase + '.pdf'
try {
    Copy-Item -LiteralPath $inputFile -Destination $tmpDoc -Force
    $word=New-Object -ComObject Word.Application
    if ($word.Documents.Count -ne 0) { throw 'La instancia no está vacía; no se modificó ningún documento abierto.' }
    $owned=$true
    $word.Visible=$false
    $word.DisplayAlerts=0
    $word.AutomationSecurity=3
    $document=$word.Documents.Open($tmpDoc,$false,$true,$false)
    foreach ($toc in $document.TablesOfContents) { $toc.Update() }
    $document.Fields.Update() | Out-Null
    $document.Repaginate()
    $document.ExportAsFixedFormat($tmpPdf,17)
    Copy-Item -LiteralPath $tmpPdf -Destination $outputFile -Force
    Write-Output ('PDF generado mediante Microsoft Word: '+$outputFile)
} finally {
    if ($document) { $document.Close(0); [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($document) }
    if ($word -and $owned) { $word.Quit(); [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($word) }
    Remove-Item -LiteralPath $tmpDoc,$tmpPdf -Force -ErrorAction SilentlyContinue
}
