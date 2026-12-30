import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
import {fileURLToPath} from 'node:url';

const root = process.env.DRONESAFE_LOG_DIR || 'C:/gta 6/Launcher/DroneTest';
const output = process.env.DRONESAFE_RUN_DIR || fileURLToPath(new URL('./runs/', import.meta.url));
const run = promisify(execFile);
const mb = bytes => Math.round(bytes / 1048576);
export function parseLog(text) {
  const field = re => text.match(re)?.[1] ?? null;
  return {
    build: field(/^build\s+Series [XS] ([\d.]+)/m),
    resolution: field(/^resolution\s+.*?(\d+x\d+)/m),
    modLoaded: /^Mod LarpFPV loaded /m.test(text),
    targetFps: Number(field(/\bdesired_fps=(\d+)/)) || null,
    frameGeneration: field(/\bframe_generation=([\w.]+)/),
    upscaler: field(/\bupscaler=(\w+)/)
  };
}
export function sessions(dir=root) {
  if (!fs.existsSync(dir)) return {available:false, sessions:[]};
  const files = fs.readdirSync(dir,{withFileTypes:true}).filter(f =>
    f.isFile() && /^(fpv-)?session(-\d{8}-\d{6})?\.log$/i.test(f.name));
  return {available:true,sessions:files.map(f=>{
    const fd=fs.openSync(path.join(dir,f.name),'r');
    try {
      const stat=fs.fstatSync(fd);
      const buf=Buffer.alloc(65536);
      const n=fs.readSync(fd,buf);
      return {name:f.name,modified:stat.mtime.toISOString(),...parseLog(buf.toString('utf8',0,n))};
    } finally {fs.closeSync(fd)}
  }).sort((a,b)=>b.modified.localeCompare(a.modified))};
}
async function systemCommand(exe,args) {
  const file=path.join(process.env.SystemRoot || 'C:/Windows','System32',exe);
  const result=await run(file,args,{windowsHide:true,timeout:4500});
  return result.stdout.trim();
}
export async function status() {
  const [game,gpu]=await Promise.all([
    systemCommand('WindowsPowerShell/v1.0/powershell.exe',['-NoProfile','-NonInteractive','-Command',
      'ConvertTo-Json -Compress -InputObject @(Get-Process -Name vodka -ErrorAction SilentlyContinue | Select-Object Id,MainWindowTitle,WorkingSet64)'])
      .then(s=>JSON.parse(s).map(p=>({pid:p.Id,ramMiB:mb(p.WorkingSet64),
        fps:Number(p.MainWindowTitle.match(/([\d.]+) fps/i)?.[1])||null}))).catch(()=>null),
    systemCommand('nvidia-smi.exe',['--query-gpu=name,utilization.gpu,memory.used,memory.total','--format=csv,noheader,nounits'])
      .then(s=>s.split(/\r?\n/).map(line=>{
        const [name,util,used,total]=line.split(/,\s*/);
        return {name,utilizationPct:Number(util),usedMiB:Number(used),totalMiB:Number(total)};
      })).catch(()=>null)
  ]);
  return {at:new Date().toISOString(),running:game===null?null:game.length>0,processes:game,
    host:{freeMiB:mb(os.freemem()),totalMiB:mb(os.totalmem()),gpu}};
}
export async function sample(label,seconds,mode='game') {
  const samples=[];
  const start=Date.now();
  do {
    const point=await status();
    samples.push(point);
    if((mode==='game' && !point.running) || Date.now()-start>=seconds*1000) break;
    await new Promise(resolve=>setTimeout(resolve,1000));
  } while(true);
  const fps=samples.flatMap(s=>s.processes?.length===1 && s.processes[0].fps!=null?[s.processes[0].fps]:[]);
  const gpu=samples.map(s=>s.host.gpu?.[0]?.utilizationPct).filter(Number.isFinite);
  const summary={label,mode,meanGpu:gpu.length?Math.round(gpu.reduce((a,b)=>a+b)/gpu.length):null,at:samples[0].at,elapsedMs:Date.now()-start,count:samples.length,
    fpsSamples:fps.length,meanFps:fps.length?Math.round(10*fps.reduce((a,b)=>a+b)/fps.length)/10:null,
    minFreeMiB:Math.min(...samples.map(s=>s.host.freeMiB)),runningAtEnd:samples.at(-1).running};
  fs.mkdirSync(output,{recursive:true});
  fs.writeFileSync(path.join(output,summary.at.replace(/[:.]/g,'-')+'.json'),JSON.stringify({summary,samples},null,2),{flag:'wx'});
  return summary;
}
export function history(){
  if(!fs.existsSync(output)) return [];
  return fs.readdirSync(output,{withFileTypes:true}).filter(f=>f.isFile()&&/^[\dT-]+Z\.json$/.test(f.name))
    .map(f=>f.name).sort().reverse().flatMap(name=>{
      try {
        const {summary}=JSON.parse(fs.readFileSync(path.join(output,name),'utf8'));
        return summary && typeof summary.label==='string' && Number.isFinite(Date.parse(summary.at))?[summary]:[];
      } catch {return []}
    }).slice(0,20);
}
if(process.argv[1]===fileURLToPath(import.meta.url)) console.log(JSON.stringify({live:await status(),...sessions()},null,2));

