import {McpServer} from '@modelcontextprotocol/sdk/server/mcp.js';
import {StdioServerTransport} from '@modelcontextprotocol/sdk/server/stdio.js';
import {z} from 'zod';
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
import {fileURLToPath} from 'node:url';
import {status,sessions,sample,history} from './studio.js';

const server=new McpServer({name:'dronesafe',version:'0.2.0'});
function tool(name,description,fn,inputSchema={},readOnlyHint=true){
  server.registerTool(name,{description,inputSchema,annotations:{readOnlyHint,destructiveHint:false,openWorldHint:false}},
    async args=>({content:[{type:'text',text:JSON.stringify(await fn(args))}]}));
}
tool('simulator_status','Read live VODKA FPS, process RAM, host free memory and NVIDIA utilization. Null is unknown.',()=>status());
tool('session_settings','Read historical launch settings only. Target FPS is not measured FPS.',()=>sessions());
tool('record_run','Save a local performance sample. Game mode stops when VODKA closes. Host mode samples even when offline.',({label,seconds,mode})=>sample(label,seconds,mode),
  {mode:z.enum(['host','game']).default('game'),label:z.string().trim().min(1).max(60),seconds:z.number().int().min(1).max(20).default(5)},false);
tool('recent_runs','List the last 20 performance summaries for comparison.',()=>history());
let trafficRun;
server.registerTool('traffic_baseline',{
  description:'Run the COCO128 car-count check. trainParking also trains and evaluates a separate simulated parking classifier. Replaces generated reports and weights.',
  inputSchema:{trainParking:z.boolean().default(false)},annotations:{readOnlyHint:false,openWorldHint:true,destructiveHint:true}
},async ({trainParking})=>{
  const cwd=fileURLToPath(new URL('.',import.meta.url));
  if(trafficRun) throw new Error('Traffic evaluation already running');
  const args=trainParking?['traffic.py','--train-parking']:['traffic.py'];
  trafficRun=promisify(execFile)(fileURLToPath(new URL('./.venv/Scripts/python.exe',import.meta.url)),
    args,{cwd,windowsHide:true,timeout:420000}).finally(()=>{trafficRun=null});
  const {stdout}=await trafficRun;
  return {content:[{type:'text',text:stdout}]};
});
await server.connect(new StdioServerTransport());

