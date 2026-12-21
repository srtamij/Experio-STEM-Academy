import http from 'node:http';
import { DatabaseSync } from 'node:sqlite';
import { randomBytes, createHash, scrypt, timingSafeEqual } from 'node:crypto';
import { promisify } from 'node:util';
import { mkdirSync, statSync, createReadStream } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const base=path.dirname(fileURLToPath(import.meta.url)), root=path.resolve(base,'../docs');
const port=Number(process.env.PORT||8080), host=process.env.HOST||'127.0.0.1';
const dbfile=process.env.DB_PATH||path.join(base,'data','academy.sqlite'), teacherKey=process.env.TEACHER_SIGNUP_KEY||'', schoolKey=process.env.SCHOOL_SIGNUP_KEY||'';
const origins=new Set((process.env.ALLOWED_ORIGINS||'').split(',').map(x=>x.trim()).filter(Boolean));
if(process.env.NODE_ENV==='production' && (!schoolKey || !teacherKey))throw Error('Production requires SCHOOL_SIGNUP_KEY and TEACHER_SIGNUP_KEY.');
if(dbfile!==':memory:')mkdirSync(path.dirname(path.resolve(dbfile)),{recursive:true});
const db=new DatabaseSync(dbfile);db.exec('PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON; PRAGMA busy_timeout=5000;');
db.exec(`
CREATE TABLE IF NOT EXISTS accounts(id TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, salt TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('student','teacher')));
CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS progress(user_id TEXT PRIMARY KEY REFERENCES accounts(id) ON DELETE CASCADE, nickname TEXT NOT NULL, grade TEXT NOT NULL, state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS classes(id INTEGER PRIMARY KEY, owner_id TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, name TEXT NOT NULL, grade TEXT NOT NULL, code TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS enrollments(class_id INTEGER NOT NULL REFERENCES classes(id) ON DELETE CASCADE,user_id TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,PRIMARY KEY(class_id,user_id));
CREATE TABLE IF NOT EXISTS assignments(id TEXT PRIMARY KEY,class_id INTEGER NOT NULL REFERENCES classes(id) ON DELETE CASCADE,kind TEXT NOT NULL,target TEXT NOT NULL,title TEXT NOT NULL,due TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS enrollments_user ON enrollments(user_id);
CREATE INDEX IF NOT EXISTS classes_owner ON classes(owner_id);
`);
const q=(sql,...args)=>db.prepare(sql).all(...args), one=(sql,...args)=>db.prepare(sql).get(...args), run=(sql,...args)=>db.prepare(sql).run(...args);
const grades=['Nursery','LKG','UKG',...Array.from({length:12},(_,i)=>String(i+1))], hash=v=>createHash('sha256').update(v).digest('hex'), rand=n=>randomBytes(n).toString('hex'), derive=promisify(scrypt);
const secureMatch=(a,b)=>timingSafeEqual(Buffer.from(hash(String(a)),'hex'),Buffer.from(hash(String(b)),'hex'));
function err(status,message){throw Object.assign(new Error(message),{status})}
const expire=()=>run('DELETE FROM sessions WHERE expires<=?',Date.now());
function session(user){expire();const token=rand(32);run('INSERT INTO sessions VALUES(?,?,?)',hash(token),user.id,Date.now()+12*3600000);return {token,user:{id:user.id,username:user.username,role:user.role}}}
function current(req){let token=(req.headers.authorization||'').match(/^Bearer ([a-f0-9]{64})$/)?.[1];if(!token)return null;return one('SELECT a.id,a.username,a.role FROM sessions s JOIN accounts a ON s.user_id=a.id WHERE s.token_hash=? AND s.expires>?',hash(token),Date.now())||null}
const attempts=new Map();
function limit(req,key,max=20){const now=Date.now(),id=(req.socket.remoteAddress||'unknown')+'|'+key;for(const [k,v] of attempts)if(v.until<now)attempts.delete(k);const a=attempts.get(id)||{n:0,until:now+15*60000};a.n++;attempts.set(id,a);if(a.n>max)err(429,'Too many attempts. Please wait 15 minutes.')}
function str(v,max){return typeof v==='string'?v.trim().slice(0,max):''}
function grade(v){if(!grades.includes(v))err(400,'Invalid grade');return v}
function json(res,status,data){res.writeHead(status,{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store'});res.end(JSON.stringify(data))}
async function body(req){if(!/^application\/json\b/i.test(req.headers['content-type']||''))err(415,'Expected JSON');let chunks=[],size=0;for await(const buf of req){size+=buf.length;if(size>120000)err(413,'Request too large');chunks.push(buf)}let b;try{b=JSON.parse(Buffer.concat(chunks).toString())}catch{err(400,'Invalid JSON')}if(!b||Array.isArray(b)||typeof b!=='object')err(400,'Invalid request');return b}
function mapBool(v,valid){let out={};if(v&&typeof v==='object'&&!Array.isArray(v))for(const [k,x] of Object.entries(v))if(valid(k)&&typeof x==='boolean')out[k]=x;return out}
const lessonId=k=>grades.some(g=>[1,2,3].some(i=>k===g+'-'+i)), projectId=k=>/^[1-9]\d?$/.test(k)&&Number(k)<=70;
function sanitize(s){if(!s||typeof s!=='object'||Array.isArray(s))err(400,'Invalid progress state');const out={lessons:mapBool(s.lessons,lessonId),projects:mapBool(s.projects,projectId),scores:{},notes:{},code:typeof s.code==='string'?s.code.slice(0,30000):'',blocks:null};for(const [k,v] of Object.entries(s.scores||{}))if(grades.includes(k)&&Number.isInteger(v)&&v>=0&&v<=100)out.scores[k]=v;for(const [k,v] of Object.entries(s.notes||{}))if(lessonId(k)&&typeof v==='string')out.notes[k]=v.slice(0,1000);if(s.blocks&&typeof s.blocks==='object'&&JSON.stringify(s.blocks).length<45000)out.blocks=s.blocks;return out}
function listAssignments(id){return q('SELECT id,kind,target,title,due FROM assignments WHERE class_id=? ORDER BY rowid',id)}
function getOwned(uid,id){const c=one('SELECT * FROM classes WHERE id=? AND owner_id=?',id,uid);if(!c)err(404,'Class not found');return c}
function classId(v){const n=Number(v);if(!Number.isSafeInteger(n)||n<1)err(400,'Invalid class');return n}
function academy(user,b){const uid=user.id;if(!b){const p=one('SELECT nickname,grade,state FROM progress WHERE user_id=?',uid);const owned=q('SELECT id,name,grade,code FROM classes WHERE owner_id=? ORDER BY id DESC',uid).map(c=>({...c,assignments:listAssignments(c.id),students:q('SELECT p.nickname,p.grade,p.state FROM enrollments e LEFT JOIN progress p ON p.user_id=e.user_id WHERE e.class_id=? LIMIT 200',c.id).map(r=>{const s=JSON.parse(r.state||'{}');return {nickname:r.nickname||'Learner',grade:r.grade||c.grade,lessons:Object.values(s.lessons||{}).filter(Boolean).length,projects:Object.values(s.projects||{}).filter(Boolean).length,scores:s.scores||{},completed:s.lessons||{},built:s.projects||{}}})}));const enrolled=q('SELECT c.id,c.name,c.grade FROM enrollments e JOIN classes c ON c.id=e.class_id WHERE e.user_id=? ORDER BY c.id DESC',uid).map(c=>({...c,assignments:listAssignments(c.id)}));return {profile:p?{...p,state:JSON.parse(p.state)}:null,owned,enrolled}}
 switch(b.action){
 case 'save': {const nickname=str(b.nickname,40)||'Learner',g=grade(b.grade),s=sanitize(b.state);run('INSERT INTO progress VALUES(?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET nickname=excluded.nickname,grade=excluded.grade,state=excluded.state',uid,nickname,g,JSON.stringify(s));return {ok:true}}
 case 'create':{if(user.role!=='teacher')err(403,'Teacher account required');const name=str(b.name,70),g=grade(b.grade);if(!name)err(400,'Enter class name');if(one('SELECT count(*) n FROM classes WHERE owner_id=?',uid).n>=30)err(400,'Class limit reached');const code=rand(6).toUpperCase();const r=run('INSERT INTO classes(owner_id,name,grade,code) VALUES(?,?,?,?)',uid,name,g,code);return {id:Number(r.lastInsertRowid),name,grade:g,code}}
 case 'join':{const c=one('SELECT id FROM classes WHERE code=?',str(b.code,12).toUpperCase());if(!c)err(404,'Class code not found');if(one('SELECT count(*) n FROM enrollments WHERE class_id=?',c.id).n>=200)err(400,'Class full');run('INSERT OR IGNORE INTO enrollments VALUES(?,?)',c.id,uid);return {ok:true}}
 case 'leave':run('DELETE FROM enrollments WHERE class_id=? AND user_id=?',classId(b.classId),uid);return {ok:true};
 case 'assign':{const c=getOwned(uid,classId(b.classId));if(user.role!=='teacher')err(403,'Teacher account required');const kind=b.kind,target=str(b.target,30),title=str(b.title,100),due=str(b.due,10);if(!title||!((kind==='lesson'&&lessonId(target))||(kind==='project'&&projectId(target)))||(due&&!/^\d{4}-\d{2}-\d{2}$/.test(due)))err(400,'Invalid assignment');if(one('SELECT count(*) n FROM assignments WHERE class_id=?',c.id).n>=100)err(400,'Assignment limit reached');run('INSERT INTO assignments VALUES(?,?,?,?,?,?)',rand(16),c.id,kind,target,title,due);return {ok:true}}
 case 'unassign':{const c=getOwned(uid,classId(b.classId));if(user.role!=='teacher')err(403,'Teacher account required');run('DELETE FROM assignments WHERE class_id=? AND id=?',c.id,str(b.assignmentId,40));return {ok:true}}
 default:err(400,'Unknown action')
 }}
async function handleApi(req,res,url){const route=url.pathname,method=req.method;
 if(route==='/api/health'&&method==='GET')return json(res,200,{status:'ok',catalogue:70,grades:15});
 if((route==='/api/register'||route==='/api/login')&&method==='POST'){
  limit(req,route,25);const b=await body(req),username=str(b.username,32).toLowerCase(),password=b.password;
  if(!/^[a-z0-9_.-]{3,32}$/.test(username)||typeof password!=='string'||password.length<10||password.length>128)err(400,'Use a 3–32 character username and a 10–128 character password.');
  if(route==='/api/register'){if(schoolKey&&!secureMatch(b.schoolKey||'',schoolKey))err(403,'School registration key is incorrect');let role=b.role==='teacher'?'teacher':'student';if(role==='teacher'&&(!teacherKey||!secureMatch(b.teacherKey||'',teacherKey)))err(403,'Teacher registration key is incorrect or not configured');if(one('SELECT id FROM accounts WHERE username=?',username))err(409,'Username unavailable');const id=rand(16),salt=rand(16),passwordHash=(await derive(password,salt,64)).toString('hex');try{run('INSERT INTO accounts VALUES(?,?,?,?,?)',id,username,passwordHash,salt,role)}catch{err(409,'Username unavailable')}return json(res,201,session({id,username,role}))}
  const u=one('SELECT * FROM accounts WHERE username=?',username);const actual=await derive(password,u?.salt||'sparkforge-missing-user-dummy',64);if(!u||!timingSafeEqual(actual,Buffer.from(u.password_hash,'hex')))err(401,'Incorrect username or password');return json(res,200,session(u))
 }
 const user=current(req);if(!user)err(401,'Sign in required');
 if(route==='/api/session'&&method==='GET')return json(res,200,{user});
 if(route==='/api/logout'&&method==='POST'){run('DELETE FROM sessions WHERE token_hash=?',hash(req.headers.authorization.slice(7)));return json(res,200,{ok:true})}
 if(route==='/api/academy'&&['GET','POST'].includes(method)){const b=method==='POST'?await body(req):null;if(b?.action==='join')limit(req,'join',45);return json(res,200,academy(user,b))}
 err(404,'Endpoint not found')
}
const types={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.txt':'text/plain; charset=utf-8','.json':'application/json','.zip':'application/zip','.svg':'image/svg+xml','.png':'image/png','.gif':'image/gif','.mp3':'audio/mpeg','.wav':'audio/wav','.ogg':'audio/ogg'};
const server=http.createServer(async(req,res)=>{try{
 res.setHeader('X-Content-Type-Options','nosniff');res.setHeader('Referrer-Policy','no-referrer');res.setHeader('X-Frame-Options','DENY');
 const url=new URL(req.url,'http://localhost');const origin=req.headers.origin;const same=origin&&(()=>{try{return new URL(origin).host===req.headers.host}catch{return false}})();
 if(origin&&(origins.has(origin)||same)){res.setHeader('Access-Control-Allow-Origin',origin);res.setHeader('Vary','Origin');res.setHeader('Access-Control-Allow-Methods','GET,POST,OPTIONS');res.setHeader('Access-Control-Allow-Headers','Content-Type,Authorization')}
 if(url.pathname.startsWith('/api/')){if(origin&&!same&&!origins.has(origin))err(403,'Origin not allowed');if(req.method==='OPTIONS'){res.writeHead(204);return res.end()}return await handleApi(req,res,url)}
 if(!['GET','HEAD'].includes(req.method))err(405,'Method not allowed');
 if(url.pathname==='/config.js'){res.writeHead(200,{'Content-Type':'text/javascript; charset=utf-8','Cache-Control':'no-store'});return res.end('window.SPARKFORGE_CONFIG={apiBase:"same-origin"};')}
 const decoded=decodeURIComponent(url.pathname);const file=path.resolve(root,'.'+(decoded==='/'?'/index.html':decoded));if(!file.startsWith(root+path.sep))err(404,'File not found');let st;try{st=statSync(file)}catch{err(404,'File not found')}if(!st.isFile())err(404,'File not found');
 res.writeHead(200,{'Content-Type':types[path.extname(file)]||'application/octet-stream','Content-Length':st.size});if(req.method==='HEAD')return res.end();createReadStream(file).pipe(res)
 }catch(e){if(res.headersSent)return res.end();if(!e.status)console.error(e);json(res,e.status||500,{error:e.status?e.message:'Server error'})}});
server.listen(port,host,()=>console.log('SparkForge listening at http://'+host+':'+port));server.on('close',()=>db.close());
