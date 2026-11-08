"""Empaqueta fuentes, documentos y dumps sin entornos, cachés ni credenciales."""
import gzip,hashlib,io,json,os,shutil,zipfile,re
from pathlib import Path
from datetime import datetime,timezone
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output';BUNDLE=OUT/'paquete_academico'

def copy(src,dst):
 dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)

def secret_patterns():
 values=set()
 def walk(value):
  if isinstance(value,dict):
   for key,item in value.items():
    if 'password' in key.lower() and isinstance(item,str) and item:values.add(item)
    else:walk(item)
  elif isinstance(value,list):
   for item in value:walk(item)
 for key,value in os.environ.items():
  if 'PASSWORD' in key.upper() and value:values.add(value)
 for key in ['WEB_DB_CONFIG','WEB_LOGIN_CONFIG','WEB_AUTH_CONFIG']:
  if not os.environ.get(key):raise RuntimeError('Cargar Entorno-Web.ps1 y Entorno.ps1 -Admin antes de empaquetar')
  walk(json.loads(os.environ[key]))
 if len(values)<7:raise RuntimeError('Faltan credenciales locales para verificar su exclusión')
 return {encoded for value in values for encoded in (value.encode('utf-8'),value.encode('utf-16-le'))}

def inspect_secrets(file,patterns):
 data=file.read_bytes()
 def scan(blob):
  if any(pattern in blob for pattern in patterns):raise RuntimeError('Credencial encontrada en '+str(file.relative_to(BUNDLE)))
 scan(data)
 if zipfile.is_zipfile(io.BytesIO(data)):
  with zipfile.ZipFile(io.BytesIO(data)) as archive:
   for name in archive.namelist():scan(archive.read(name))
 if file.suffix=='.gz':scan(gzip.decompress(data))
 if file.name.lower() in {'credentials.xml','keyfile','mongod.cfg','.env'}:
  raise RuntimeError('Configuración local excluida: '+str(file.relative_to(BUNDLE)))

def main():
 patterns=secret_patterns()
 BUNDLE.mkdir(exist_ok=False)
 report=ROOT/'tmp/entrega/render_final/Informe_implementacion.pdf'
 copy(report,OUT/'entrega/Informe_implementacion.pdf')
 for name in ['Informe_implementacion.docx','Informe_implementacion.pdf','Presentacion_telecom_validada.pptx']:
  copy(OUT/'entrega'/name,BUNDLE/'01_Informe_y_presentacion'/name)
 copy(OUT/'entrega/Modelos_y_mapas.pdf',BUNDLE/'02_Modelos/Modelos_y_mapas.pdf')
 for file in (OUT/'entrega/diagramas').iterdir():copy(file,BUNDLE/'02_Modelos'/file.name)
 for file in (ROOT/'diagramas').glob('*.mmd'):copy(file,BUNDLE/'02_Modelos/Fuentes_Mermaid'/file.name)
 for folder in ['oracle','mongodb']:
  for file in (ROOT/folder).iterdir():
   if file.is_file():copy(file,BUNDLE/'03_Scripts_bases'/folder/file.name)
 copy(OUT/'entrega/documentos_ejemplo.json',BUNDLE/'03_Scripts_bases/documentos_ejemplo.json')
 copy(OUT/'entrega/documentos_ejemplo.json',BUNDLE/'01_Informe_y_presentacion/anexos/documentos_ejemplo.json')
 # La aplicación conserva su estructura de directorios para ser revisada/ejecutada.
 base=BUNDLE/'04_Aplicacion'
 for folder in ['app','web','web_api','scripts','tests','tests_web','oracle','mongodb','diagramas']:
  for file in (ROOT/folder).rglob('*'):
   if not file.is_file():continue
   rel=file.relative_to(ROOT);parts=set(rel.parts)
   if parts.intersection({'node_modules','__pycache__','.sites-runtime'}) or file.suffix in {'.pyc','.tsbuildinfo'}:continue
   if file.is_symlink() or not file.resolve().is_relative_to(ROOT):raise RuntimeError('Enlace fuera del proyecto')
   copy(file,base/rel)
 for pattern in ['*.cmd','*.md','requirements.txt','.env.example','.gitignore']:
  for file in ROOT.glob(pattern):copy(file,base/file.name)
 # Copia exacta del respaldo certificado, no de las instantáneas JSON previas.
 backup=Path((ROOT/'exportaciones/ultimo_respaldo.txt').read_text(encoding='utf-8-sig').strip())
 if not backup.resolve().is_relative_to(ROOT/'exportaciones'):raise RuntimeError('Respaldo fuera del proyecto')
 for file in backup.rglob('*'):
  if file.is_file():copy(file,BUNDLE/'05_Exportaciones'/file.relative_to(backup))
 allowed={'auditoria','formularios','reportes','respaldos','web'}
 for file in (ROOT/'evidencias').rglob('*'):
  if not file.is_file():continue
  rel=file.relative_to(ROOT/'evidencias')
  if (len(rel.parts)>1 and rel.parts[0] in allowed) or (len(rel.parts)==1 and not file.name.startswith('entorno-')):
   copy(file,BUNDLE/'06_Evidencias'/rel)
 copy(OUT/'entrega/fuentes.json',BUNDLE/'07_Guias/fuentes.json')
 for name in ['ENTREGA_ACADEMICA.md','RESPALDOS_Y_RESTAURACION.md','ENTORNO_INSTALADO.md','VERSION_WEB.md','APLICACION.md','AUDITORIA_Y_CONCURRENCIA.md']:
  copy(ROOT/name,BUNDLE/'07_Guias'/name)
 copy(ROOT/'ENTREGA_ACADEMICA.md',BUNDLE/'LEEME.md')
 manifest={'creado_utc':datetime.now(timezone.utc).isoformat(),'integrante_confirmado':'Jesús Cordova Cornejo','codigo':'202212095',
 'pendientes_identificacion':['segundo integrante y código','docente','sección'],'pendientes_academicos':['ensayo','seguimiento real en clases'],
 'paginas_informe':len(PdfReader(report).pages),'diapositivas':14,'fuentes_aplicacion':True,'credenciales_incluidas':False,
 'comprobacion_credenciales':'Valores locales contrastados en archivos, componentes DOCX/PPTX y contenido gzip; configuraciones locales excluidas',
 'archivos':{}}
 for file in sorted(BUNDLE.rglob('*')):
  if file.is_file():
   inspect_secrets(file,patterns)
   manifest['archivos'][file.relative_to(BUNDLE).as_posix()]={'bytes':file.stat().st_size,'sha256':hashlib.sha256(file.read_bytes()).hexdigest()}
 (BUNDLE/'MANIFIESTO_ENTREGA.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
 archive=Path(shutil.make_archive(str(OUT/'Entrega_BD2_Telecom'),'zip',root_dir=BUNDLE))
 with zipfile.ZipFile(archive) as z:
  assert z.testzip() is None
  for name,entry in manifest['archivos'].items():assert hashlib.sha256(z.read(name)).hexdigest()==entry['sha256']
 digest=hashlib.sha256(archive.read_bytes()).hexdigest()
 (OUT/'Entrega_BD2_Telecom.zip.sha256.txt').write_text(digest+'  '+archive.name+'\n',encoding='utf-8')
 print(json.dumps({'zip':str(archive),'bytes':archive.stat().st_size,'archivos':len(manifest['archivos']),'paginas':manifest['paginas_informe'],'sha256':digest}))

if __name__=='__main__':main()
