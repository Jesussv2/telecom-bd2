export type Json=string|number|boolean|null|Json[]|{[key:string]:Json};
export type Row=Record<string,Json>;
export type Field={kind:string;integer?:boolean;required:boolean;readonly?:boolean;enum?:(string|number)[];ref?:[string,string]|null;maxLength?:number;label:string;format?:string;hint?:string;placeholder?:string;inputMode?:'numeric'|'tel'|'email';sortable?:boolean;document_lengths?:Record<string,number>;spec?:{bsonType:string;items?:{bsonType:string;properties?:Record<string,{bsonType:string}>}}};
export type Entity={label:string;singular:string;create_label:string;fields:Record<string,Field>;columns:string[];sections:[string,string[]][];primary:string;filter:string|null;storage:string;geography_filter?:boolean};
export type Meta={groups:Record<string,string[]>;entities:Record<string,Entity>};
export type Session={username:string;display:string;role:'operator'|'reader';csrf:string;admin:boolean;must_change:boolean};
export type Page={rows:Row[];references?:Record<string,Record<string,string>>;total:number;page:number;page_size:number};
export type Dashboard={counts:Record<string,number>;pending:number;critical:number;recent:Row[]};
let csrf='';
export function useToken(token:string){csrf=token}
export class ApiError extends Error{status:number;errors:Record<string,string>;scope?:string;constructor(status:number,message:string,errors:Record<string,string>={},scope?:string){super(message);this.status=status;this.errors=errors;this.scope=scope}}
export async function api<T>(path:string,options:RequestInit={}):Promise<T>{
 let response:Response;
 try{response=await fetch('/api'+path,{...options,credentials:'same-origin',headers:{'Content-Type':'application/json',...(options.method&&options.method!=='GET'?{'X-CSRF-Token':csrf}:{}),...options.headers}})}
 catch(error){if(error instanceof TypeError)throw new ApiError(0,'No se pudo conectar con el servidor local. Abre Abrir-Web.cmd en la carpeta del proyecto y vuelve a intentarlo.');throw error}
 const body=await response.json().catch(()=>({detail:'No se recibió una respuesta válida.'}));
 if(!response.ok){if(response.status===401&&!path.startsWith('/auth/'))window.dispatchEvent(new Event('telecom:expired'));throw new ApiError(response.status,typeof body.detail==='string'?body.detail:'Revisa los datos del formulario.',body.errors??{},body.scope);}
 return body as T;
}
export const send=(values:unknown)=>JSON.stringify(values);
export function nested(row:Row,path:string):Json|undefined{let value:Json|undefined=row;for(const key of path.split('.'))value=value&&typeof value==='object'&&!Array.isArray(value)?value[key]:undefined;return value}
export function human(value:unknown){return String(value??'').replaceAll('_',' ').toLocaleLowerCase('es').replace(/^./,c=>c.toUpperCase())}
export function lima(value:string){const date=new Date(value);return Number.isNaN(date.getTime())?value:new Intl.DateTimeFormat('es-PE',{dateStyle:'medium',timeStyle:'short',timeZone:'America/Lima'}).format(date)}
export function localDate(value?:Json){
 if(typeof value==='string'&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?$/.test(value))return value;
 const date=value?new Date(String(value)):new Date();if(Number.isNaN(date.getTime()))return '';
 const parts=new Intl.DateTimeFormat('sv-SE',{timeZone:'America/Lima',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'}).format(date);
 return parts.replace(' ','T');
}
export function display(field:string,value:Json|undefined):string{
 if(value===null||value===undefined||value==='')return '—';
 if(['monto','cargo_mensual','precio_pactado'].includes(field))return new Intl.NumberFormat('es-PE',{style:'currency',currency:'PEN'}).format(Number(value));
 if((field.startsWith('fecha')||['inicio','fin'].includes(field))&&typeof value==='string')return ['fecha_inicio','fecha_fin','fecha_instalacion'].includes(field)?value.slice(0,10):lima(value);
 if(typeof value==='object')return JSON.stringify(value);
 return ['estado','severidad','prioridad','resultado','tipo','medio','nivel','categoria','servicio'].includes(field)?human(value):String(value);
}
