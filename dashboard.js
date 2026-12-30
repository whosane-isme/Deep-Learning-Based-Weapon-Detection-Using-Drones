import http from 'node:http';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {z} from 'zod';
import {status, sessions, sample, history} from './studio.js';

const files = new Map([
  ['/', ['index.html','text/html']],
  ['/ui.js',['ui.js','text/javascript']],
  ['/style.css',['style.css','text/css']]
]);
const schema=z.object({
  label:z.string().trim().min(1).max(60),
  seconds:z.number().int().min(1).max(20),
  mode:z.enum(['host','game'])
}).strict();

export function dashboard(){
  let recording=false, pending;
  return http.createServer(async (req,res)=>{
    const origin='http://127.0.0.1:'+req.socket.localPort;
    res.setHeader('Cache-Control','no-store');
    res.setHeader('Content-Security-Policy',"default-src 'self'; frame-ancestors 'none'; base-uri 'none'");
    const json=(code,obj)=>res.writeHead(code,{'Content-Type':'application/json'}).end(JSON.stringify(obj));
    if('http://'+req.headers.host!==origin || (req.headers.origin && req.headers.origin!==origin)) return json(403,{error:'origin'});
    try{
      if(req.method==='GET'){
        if(files.has(req.url)){
          const [name,type]=files.get(req.url);
          const body=readFileSync(new URL('./web/'+name,import.meta.url));
          return res.writeHead(200,{'Content-Type':type+'; charset=utf-8'}).end(body);
        }
        if(req.url==='/live'){
          pending??=status().finally(()=>{pending=null});
          return json(200,await pending);
        }
        if(req.url==='/archive') return json(200,{...sessions(),runs:history(),recording});
      }
      if(req.method==='POST' && req.url==='/record'){
        if(req.headers.origin!==origin || req.headers['content-type']!=='application/json') return json(403,{error:'origin'});
        let body='';
        req.setEncoding('utf8');
        for await(const part of req){body+=part;if(body.length>1024)return json(413,{error:'size'})}
        const input=schema.safeParse(JSON.parse(body));
        if(!input.success)return json(400,{error:'input'});
        if(recording)return json(409,{error:'busy'});
        recording=true;
        const {label,seconds,mode}=input.data;
        try{return json(200,await sample(label,seconds,mode))}
        finally{recording=false}
      }
      return json(404,{error:'unknown'});
    }catch(e){return json(e instanceof SyntaxError?400:500,{error:'request'})}
  });
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
  dashboard().listen(4317,'127.0.0.1',()=>console.log('DroneSafe Studio http://127.0.0.1:4317'));
}
