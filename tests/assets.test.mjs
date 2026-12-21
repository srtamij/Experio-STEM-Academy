import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,readdirSync,statSync,existsSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import vm from 'node:vm';
const packed=n=>JSON.parse(gunzipSync(Buffer.from(readFileSync('docs/'+n+'.txt','utf8'),'base64')));
test('15 grades, 45 lessons, seventy project assets and valid source links',()=>{
 const ctx={window:{}};vm.runInNewContext(readFileSync('docs/curriculum.js','utf8'),ctx);
 const gs=ctx.window.CURRICULUM;assert.equal(gs.length,15);assert.equal(gs.flatMap(g=>g.lessons).length,45);
 const catalog=packed('catalogue');assert.equal(catalog.length,70);
 const ids=new Set();
 for(let i=0;i<7;i++){const details=packed('details-'+i),meshes=packed('meshes-'+i);for(const key of Object.keys(details)){const p=catalog.find(p=>p.id===+key);assert.ok(p);ids.add(+key);assert.ok(details[key].manifest.length);assert.ok(meshes[key].length);for(const [name,color,v,t] of meshes[key]){assert.ok(name);assert.match(color,/^#[0-9a-f]{6}$/i);assert.equal(v.length%3,0);assert.equal(t.length%3,0);assert.ok(t.every(n=>Number.isInteger(n)&&n>=0&&n<v.length/3))}
 const file='docs/downloads/'+p.dir+'.zip';assert.ok(existsSync(file));assert.ok(statSync(file).size>1000);assert.equal(readFileSync(file).subarray(0,2).toString(),'PK')}}
 assert.equal(ids.size,70);assert.equal(readdirSync('docs/downloads').length,70);for(const name of ['blockly.js','en.js','blocks.js','python.js','skulpt.js','skulpt-stdlib.js'])assert.ok(statSync('docs/vendor/'+name).size>1000);
});
