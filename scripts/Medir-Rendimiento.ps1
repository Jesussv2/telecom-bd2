param([switch]$Calibrar,[int[]]$Volumenes=@(60,3000),[int[]]$Usuarios=@(1,5,10),[int]$Duracion=300)
& (Join-Path $PSScriptRoot 'Medir-Carga.ps1') -Calibrar:$Calibrar -Volumenes $Volumenes -Usuarios $Usuarios -Duracion $Duracion
exit $LASTEXITCODE
