// Ejecutar con telecom_app o telecom_lector.
const base = db.getSiblingDB('telecom_operaciones');
printjson(base.consumos_servicio.find({id_linea:1}).sort({fecha:-1}).toArray());
printjson(base.consumos_servicio.aggregate([
  {$group:{_id:{servicio:'$servicio',unidad:'$unidad'},total:{$sum:'$cantidad'}}},
  {$sort:{'_id.servicio':1}}
]).toArray());
printjson(base.eventos_red.find({tipo:'FALLO_ANTENA'}).sort({fecha:-1}).toArray());
printjson(base.reportes_incidencia.find({id_solicitud:1}).toArray());
