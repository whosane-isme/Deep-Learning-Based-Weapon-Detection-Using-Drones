import test from 'node:test';
import assert from 'node:assert/strict';
import {dashboard} from './dashboard.js';

test('Dashboard rejects foreign origins, invalid recordings and non-public files',async t=>{
  const server=dashboard();
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  t.after(()=>server.close());
  const base='http://127.0.0.1:'+server.address().port;
  const post=(origin,seconds)=>fetch(base+'/record',{method:'POST',
    headers:{origin,'Content-Type':'application/json'},
    body:JSON.stringify({label:'test',seconds,mode:'host'})});
  assert.match(await (await fetch(base)).text(),/DroneSafe Studio/);
  assert.equal((await post('https://example.org',1)).status,403);
  assert.equal((await post(base,21)).status,400);
  assert.equal((await fetch(base+'/server.js')).status,404);
});
