-- Ejecutar como TELECOM_OWNER. Consultas de solo lectura.
SELECT c.nombre, l.numero, p.nombre AS plan, ct.precio_pactado
FROM CLIENTE c JOIN CONTRATO ct ON ct.id_cliente=c.id_cliente
JOIN LINEA l ON l.id_contrato=ct.id_contrato
JOIN PLAN_SERVICIO p ON p.id_plan=ct.id_plan
ORDER BY c.id_cliente,l.id_linea;

SELECT periodo,COUNT(*) AS pagos,SUM(monto) AS total_soles
FROM PAGO WHERE estado='REGISTRADO' GROUP BY periodo ORDER BY periodo;

SELECT eb.codigo,COUNT(a.id_antena) AS antenas
FROM ESTACION_BASE eb LEFT JOIN ANTENA a ON a.id_estacion=eb.id_estacion
GROUP BY eb.codigo ORDER BY eb.codigo;

SELECT estado,prioridad,COUNT(*) AS solicitudes
FROM SOLICITUD_ATENCION GROUP BY estado,prioridad ORDER BY estado,prioridad;
