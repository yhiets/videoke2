const ROOM='ninzvk-7f3c9a21b8d4';
const ID=/^[a-f0-9]{32}$/;
const COMMANDS=new Set(['play','pause','stop','next','volume_up','volume_down']);
const json=(status,data)=>Response.json(data,{status,headers:{'Cache-Control':'no-store'}});
const valid=p=>p&&typeof p==='object'&&((p.t==='cmd'&&COMMANDS.has(p.action))||(p.t==='reserve'&&typeof p.id==='string'&&/^[A-Za-z0-9_-]{11}$/.test(p.id))||(p.t==='remove'&&typeof p.uid==='string'&&p.uid.length>0&&p.uid.length<=100));
async function equal(a,b){if(typeof a!=='string'||typeof b!=='string')return false; const enc=new TextEncoder(); const x=new Uint8Array(await crypto.subtle.digest('SHA-256',enc.encode(a))),y=new Uint8Array(await crypto.subtle.digest('SHA-256',enc.encode(b)));let d=0;for(let i=0;i<x.length;i++)d|=x[i]^y[i];return d===0;}
async function invite(env){return token(env,'qr-invite-v1');}
async function hostToken(env){return token(env,'host-device-v1');}
async function token(env,client){const e=new TextEncoder();const k=await crypto.subtle.importKey('raw',e.encode(env.TOKEN_SECRET),{name:'HMAC',hash:'SHA-256'},false,['sign']);const s=await crypto.subtle.sign('HMAC',k,e.encode(ROOM+':'+client));return Array.from(new Uint8Array(s),b=>b.toString(16).padStart(2,'0')).join('');}
export default {async fetch(req,env){
 const origin=req.headers.get('Origin')||'';
 // Keep the production Vercel origin as a safe default, while allowing
 // additional exact origins through ALLOWED_ORIGIN (comma-separated).
 const configured=String(env.ALLOWED_ORIGIN||'').split(',').map(v=>v.trim()).filter(Boolean);
 const normalize=v=>{try{return new URL(v).origin;}catch{return '';}}; 
 const allowedOrigins=new Set(['https://videoke2.vercel.app',...configured.map(normalize)].filter(Boolean));
 const originAllowed=!!origin&&allowedOrigins.has(normalize(origin));
 const cors=originAllowed?{
  'Access-Control-Allow-Origin':origin,
  'Access-Control-Allow-Methods':'POST, OPTIONS',
  'Access-Control-Allow-Headers':'Content-Type',
  'Access-Control-Max-Age':'86400',
  'Vary':'Origin',
  'Cache-Control':'no-store'
 }:null;
 // Preflight must be handled before route/method validation.
 if(req.method==='OPTIONS'){
  if(!originAllowed)return json(403,{error:'origin not allowed'});
  return new Response(null,{status:204,headers:cors});
 }
 let res;
 try{
  if(!originAllowed)res=json(403,{error:'origin not allowed'});
  else if(new URL(req.url).pathname!='/remote'||req.method!=='POST')res=json(404,{error:'route'});
  else if(!env.HOST_KEY||env.HOST_KEY.length<24||!env.TOKEN_SECRET||env.TOKEN_SECRET.length<32)res=json(503,{error:'configuration'});
  else {const id=env.ROOMS.idFromName(ROOM);res=await env.ROOMS.get(id).fetch(req);}
 }catch{res=json(503,{error:'cloud unavailable'});}
 if(!cors)return res;
 const h=new Headers(res.headers);for(const [k,v] of Object.entries(cors))h.set(k,v);
 return new Response(res.body,{status:res.status,headers:h});
}};
export class Room {
 constructor(ctx,env){this.ctx=ctx;this.env=env;this.s=ctx.storage;}
 async fetch(req){try{
 const raw=await req.text();if(raw.length>200000)return json(413,{error:'size'});const d=JSON.parse(raw);if(!d||d.room!==ROOM)return json(400,{error:'room'});
 const now=Date.now(), op=d.op, c=d.client;
 if(op==='join'){
  if(typeof c!=='string'||!ID.test(c)||!await equal(d.invite,await invite(this.env)))return json(403,{error:'pin'});
  return json(200,{token:await token(this.env,c)});
 }
 if(op==='host_pair'){
  if(!await equal(d.key,this.env.HOST_KEY))return json(403,{error:'host'});
  return json(200,{hostToken:await hostToken(this.env)});
 }
 if(['host_poll','host_ack','host_state'].includes(op)){
  if(!await equal(d.hostToken,await hostToken(this.env))&&!await equal(d.key,this.env.HOST_KEY))return json(403,{error:'host'});
  if(op==='host_state'){if(!d.state||typeof d.state!=='object'||JSON.stringify(d.state).length>150000)return json(400,{error:'state'});await this.s.put('state',{state:d.state,seen:new Date(now).toISOString()});return json(200,{ok:true});}
  if(op==='host_ack'){if(typeof d.id!=='string'||!ID.test(d.id)||!d.result||typeof d.result!=='object'||JSON.stringify(d.result).length>2000)return json(400,{error:'id'});const k='cmd:'+d.id;const row=await this.s.get(k);if(row&&!row.result){row.result=d.result;await this.s.put(k,row);}return json(200,{ok:true});}
  const rows=await this.s.list({prefix:'cmd:'});const commands=[];let clients=0;
  for(const [k,row] of rows){if(now-row.created>120000){await this.s.delete(k);continue;}if(!row.result&&now-row.created<30000)commands.push(row);}
  commands.sort((a,b)=>a.created-b.created||a.id.localeCompare(b.id));
  const seen=await this.s.list({prefix:'client:'});for(const [k,t] of seen){if(now-t<45000)clients++;else if(now-t>120000)await this.s.delete(k);}
  return json(200,{commands:commands.slice(0,50),clients,invite:await invite(this.env)});
 }
 if(!['poll','send'].includes(op)||typeof c!=='string'||!ID.test(c)||!await equal(d.token,await token(this.env,c)))return json(403,{error:'auth'});
 await this.s.put('client:'+c,now);
 const state=await this.s.get('state');
 if(op==='send'){
  if(typeof d.id!=='string'||!ID.test(d.id)||!valid(d.payload))return json(400,{error:'command'});
  if(!state||now-Date.parse(state.seen)>20000)return json(409,{error:'host offline'});
  const k='cmd:'+d.id, old=await this.s.get(k);if(old){if(old.client!==c)return json(409,{error:'id conflict'});return json(200,{ok:true});}
  await this.s.put(k,{id:d.id,client:c,payload:d.payload,created:now,result:null});return json(200,{ok:true});
 }
 const results=[];if(Array.isArray(d.ids))for(const id of d.ids.slice(0,20)){if(typeof id==='string'&&ID.test(id)){const row=await this.s.get('cmd:'+id);if(row&&row.client===c)results.push({id,result:row.result});}}
 return json(200,{room:state||null,results});
 }catch{return json(400,{error:'request'});}}
}
