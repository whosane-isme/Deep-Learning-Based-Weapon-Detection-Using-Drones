import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {Client} from '@modelcontextprotocol/sdk/client/index.js';
import {StdioClientTransport} from '@modelcontextprotocol/sdk/client/stdio.js';
import {sessions,parseLog} from './studio.js';

test('Missing fields remain unknown',()=>{
  assert.equal(parseLog('').targetFps,null);
  assert.equal(parseLog('settings desired_fps=40').targetFps,40);
});
test('MCP tool discovery, session filtering, live metrics and local runs',async t=>{
  const temp=mkdtempSync(join(tmpdir(),'dronesafe-'));
  const client=new Client({name:'test',version:'1'});
  t.after(async()=>{await client.close();rmSync(temp,{recursive:true,force:true})});
  assert.equal(sessions(join(temp,'missing')).available,false);
  writeFileSync(join(temp,'fpv-session.log'),'Mod LarpFPV loaded (private).\nbuild  Series X 1.0.2.1\nresolution output: 2560x1440');
  writeFileSync(join(temp,'other.log'),'private');
  await client.connect(new StdioClientTransport({command:process.execPath,args:[resolve('server.js')],
    env:{...process.env,DRONESAFE_LOG_DIR:temp,DRONESAFE_RUN_DIR:temp}}));
  assert.ok((await client.listTools()).tools.some(tool=>tool.name==='traffic_baseline'));
  async function call(name,args={}){
    const result=await client.callTool({name,arguments:args});
    assert.ok(!result.isError,result.content[0].text);
    return JSON.parse(result.content[0].text);
  }
  const logs=await call('session_settings');
  if(process.env.TEST_TRAFFIC==='1'){
    const {coco_smoke_test:report,synthetic_parking:parking}=await call('traffic_baseline',{trainParking:true});
    assert.ok(parking.reload_verified);
    assert.equal(parking.test.spaces,720);
    assert.ok(parking.test.mae<parking.baseline_mae);
    assert.equal(report.all.images,126);
    assert.equal(report.with_cars.actual,46);
    assert.equal(report.with_cars.images+report.without_cars.images,report.all.images);
  }
  assert.equal(logs.sessions.length,1);
  assert.equal(logs.sessions[0].modLoaded,true);
  assert.equal(logs.sessions[0].resolution,'2560x1440');
  assert.ok(!JSON.stringify(logs).includes('private'));
  assert.ok((await call('simulator_status')).host.totalMiB>0);
  assert.equal((await client.callTool({name:'record_run',arguments:{label:'bad',seconds:999}})).isError,true);
  const summary=await call('record_run',{label:'check',seconds:1});
  assert.deepEqual((await call('recent_runs'))[0],summary);
});
