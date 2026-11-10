param([string]$PaqueteRespaldo,[string]$UsuarioInicial,[string]$NombreInicial)
$ErrorActionPreference='Stop'
try {
    Write-Host 'Instalar Telecom con el respaldo academico de 900 registros.'
    Write-Host 'Usar exclusivamente en una computadora nueva para este proyecto, con las herramientas previas instaladas.'
    if(-not $PaqueteRespaldo){
        Add-Type -AssemblyName System.Windows.Forms
        $picker=New-Object System.Windows.Forms.OpenFileDialog
        $picker.Title='Selecciona el ZIP academico de Telecom'
        $picker.Filter='Paquete ZIP (*.zip)|*.zip'
        try {
            if($picker.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK){Write-Host 'Instalacion cancelada antes de modificar archivos.';exit 0}
            $PaqueteRespaldo=$picker.FileName
        } finally {$picker.Dispose()}
    }
    if(-not $UsuarioInicial){$UsuarioInicial=Read-Host 'Usuario personal (ejemplo: fabrizio.castillo)'}
    if(-not $NombreInicial){$NombreInicial=Read-Host 'Nombre completo de la persona'}
    & (Join-Path $PSScriptRoot 'Instalar-Telecom.ps1') -Modo Instalar -PaqueteRespaldo $PaqueteRespaldo -UsuarioInicial $UsuarioInicial -NombreInicial $NombreInicial
    exit $LASTEXITCODE
} catch {
    Write-Host ('No se completo la instalacion: '+$_.Exception.Message)
    exit 1
}
