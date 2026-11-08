// Antes de load(), definir DB2_DEMO_DB con una base restaurada por el proyecto.
if (typeof DB2_DEMO_DB !== 'string' || !/^telecom_restore_[a-f0-9]{12}$/.test(DB2_DEMO_DB)) {
  throw new Error('Use exclusivamente una base telecom_restore_identificador');
}
const demoSession=db.getMongo().startSession();
demoSession.startTransaction();
try {
  const coll=demoSession.getDatabase(DB2_DEMO_DB).logs_tecnicos;
  const sample=coll.findOne();
  if (!sample) throw new Error('La copia no contiene registros de muestra');
  sample._id=new ObjectId();
  coll.insertOne(sample);
  if (!coll.findOne({_id:sample._id})) throw new Error('Fallo de creacion o consulta');
  coll.updateOne({_id:sample._id},{$set:{mensaje:'Demostracion editada'}});
  if (coll.findOne({_id:sample._id}).mensaje!=='Demostracion editada') throw new Error('Fallo de edicion');
  coll.deleteOne({_id:sample._id});
  if (coll.countDocuments({_id:sample._id})!==0) throw new Error('Fallo de eliminacion');
  print('CRUD MONGODB OK EN '+DB2_DEMO_DB+' SIN DOCUMENTOS TEMPORALES');
} finally {
  try {demoSession.abortTransaction();} finally {demoSession.endSession();}
}
