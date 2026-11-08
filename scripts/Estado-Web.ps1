. (Join-Path $PSScriptRoot 'Rutas.ps1')
$url='http://127.0.0.1:'+ $WebPort
try{
    $state=Invoke-RestMethod -Uri ($url+'/api/status') -TimeoutSec 4
    Write-Host ('Proceso: activo. Disponibilidad: '+$state.status)
    foreach($dependency in $state.dependencies.PSObject.Properties){Write-Host ($dependency.Name+': '+$(if($dependency.Value.ok){'disponible'}else{'fallo ('+$dependency.Value.type+')'}))}
    Write-Host ('Consistencia: '+$state.integrity.status+' | Ultimo exito: '+$state.integrity.last_success+' | Referencia de fallo: '+$state.integrity.error_id)
}catch{Write-Host 'El servidor no responde. Revisa el supervisor y los registros locales.'}
$file=Join-Path $RuntimeRoot 'server\supervisor.json'
if(Test-Path -LiteralPath $file){$supervision=Get-Content -LiteralPath $file -Raw | ConvertFrom-Json;Write-Host ('Supervisor: '+$supervision.status+' | Reinicios: '+$supervision.restarts)}
Write-Host ('Registros privados: '+(Join-Path $RuntimeRoot 'logs'))
