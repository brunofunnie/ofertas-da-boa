import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,rm,readFile,stat} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {saveConfig,publicConfig,listModels,readImage} from './index.js';
process.env.AI_ALLOWED_HOSTS = 'example.org,another.example,api.example';

test('configuração preserva segredo e não o expõe na resposta', async () => {
 const dir=await mkdtemp(join(tmpdir(),'ofertas-ai-'));const path=join(dir,'config.json');
 try {await saveConfig({provider:'openai',base_url:'https://example.org/v1',model:'vision',api_key:'segredo'},path);
 const result=await publicConfig(path);assert.equal(result.model,'vision');assert.equal(result.has_key,true);assert.ok(!JSON.stringify(result).includes('segredo'));
 await saveConfig({provider:'openai',base_url:'https://example.org/v1',model:'vision2',api_key:''},path);assert.equal(JSON.parse(await readFile(path,'utf8')).openai.api_key,'segredo');assert.equal((await stat(path)).mode & 0o777,0o600);
 await saveConfig({provider:'openai',base_url:'https://another.example/v1',model:'vision',api_key:''},path);assert.equal(JSON.parse(await readFile(path,'utf8')).openai.api_key,'');
 await assert.rejects(saveConfig({provider:'openai',base_url:'file:///etc/passwd',model:'x'},path),/URL/);
 }finally{await rm(dir,{recursive:true,force:true});}
});

test('consulta modelos e envia imagem para API compatível', async () => {
 const config={provider:'openai',base_url:'https://api.example/v1',model:'vision',api_key:'key'};const calls=[];
 const mock=async (url,options)=>{calls.push({url,options});return new Response(JSON.stringify(url.endsWith('/models')?{data:[{id:'vision'},{id:'vision-2'}]}:{choices:[{message:{content:'{"products":[]}'}}]}));};
 assert.deepEqual(await listModels(config,mock),['vision','vision-2']);
 assert.equal(await readImage(config,'Leia',Buffer.from('x'),'image/jpeg',mock),'{"products":[]}');
 const request=JSON.parse(calls[1].options.body);assert.equal(request.model,'vision');assert.equal(request.messages[0].content[1].image_url.url,'data:image/jpeg;base64,eA==');
});

test('API salva e lista modelos sem devolver a chave e rejeita origem externa', async () => {
 const {Database,createApp}=await import('../server.js');
 const dir=await mkdtemp(join(tmpdir(),'ofertas-ai-http-'));const path=join(dir,'config.json');
 const originalFetch=globalThis.fetch; globalThis.fetch=async (url,options)=>String(url)==='https://example.org/v1/models' ? new Response(JSON.stringify({data:[{id:'modelo-vision'}]})) : originalFetch(url,options);
 const db=new Database(':memory:'), server=createApp(db,[],{aiConfigPath:path,resolveUser:()=>({sub:'legacy-admin',email:'brunodeoliveira@gmail.com',name:'Admin',admin:true})});await new Promise(r=>server.listen(0,'127.0.0.1',r));const root=`http://127.0.0.1:${server.address().port}`;
 const config={provider:'openai',base_url:'https://example.org/v1',model:'modelo-vision',api_key:'segredo'};
 const post=async (name,data,origin)=>fetch(`${root}/api/${name}`,{method:'POST',headers:{'content-type':'application/json',...(origin?{origin}:{})},body:JSON.stringify(data)});
 try {const saved=await post('ai-config',config);assert.equal(saved.status,200);assert.ok(!(await saved.text()).includes('segredo'));
 const current=await (await fetch(`${root}/api/ai-config`)).json();assert.equal(current.provider,'openai');assert.equal(current.has_key,true);assert.ok(!JSON.stringify(current).includes('segredo'));
 const models=await post('ai-models',{...config,api_key:''});assert.deepEqual((await models.json()).models,['modelo-vision']);assert.equal((await post('ai-config',config,'https://outside.example')).status,403);
 } finally {await new Promise(r=>server.close(r));db.close();globalThis.fetch=originalFetch;await rm(dir,{recursive:true,force:true});}
});

test('o provedor selecionado extrai ofertas de imagens', async () => {
 const {extractFlyerImage}=await import('../providers/bom-lugar/index.js');const dir=await mkdtemp(join(tmpdir(),'ofertas-ai-flyer-')),path=join(dir,'config.json');const previous=process.env.AI_CONFIG_PATH, original=globalThis.fetch;
 try {await saveConfig({provider:'openai',base_url:'https://example.org/v1',model:'vision',api_key:''},path);process.env.AI_CONFIG_PATH=path;
 globalThis.fetch=async (url,opts)=>{assert.equal(url,'https://example.org/v1/chat/completions');assert.equal(JSON.parse(opts.body).model,'vision');return new Response(JSON.stringify({choices:[{message:{content:'```json\n{"is_promotion":true,"valid_from":"2026-10-01","valid_until":"2026-10-31","products":[{"name":"Arroz 5kg","price":10}]}\n```'}}]}));};
 const offers=await extractFlyerImage(Buffer.from('x'),'image/jpeg','https://instagram.com/p/x','2026-10-29',{requirePromotion:true});assert.equal(offers[0].price,1000);
 }finally{globalThis.fetch=original;if(previous===undefined)delete process.env.AI_CONFIG_PATH;else process.env.AI_CONFIG_PATH=previous;await rm(dir,{recursive:true,force:true});}
});

test('bloqueia destinos privados, locais e esquemas inseguros na API de IA', async () => {
 for (const url of ['http://127.0.0.1:1234/v1','https://127.0.0.1/v1','https://[::1]/v1','https://[::ffff:7f00:1]/v1','https://169.254.169.254/v1','https://192.168.1.1/v1','http://example.com/v1']) {
  await assert.rejects(listModels({provider:'openai',base_url:url,api_key:''}), /URL|endereço|destino/i);
 }
});

test('consulta DNS bloqueia destinos privados e misturados antes de conectar', async () => {
 const {createSafeLookup}=await import('./network.js');
 const lookup=(addresses)=>createSafeLookup((_host,_opts,cb)=>cb(null,addresses));
 for(const addresses of [[{address:'127.0.0.1',family:4}],[{address:'1.1.1.1',family:4},{address:'::1',family:6}]]) {
  const error=await new Promise(resolve=>lookup(addresses)('example.test',{},err=>resolve(err)));assert.ok(error);
 }
 const addresses=[{address:'1.1.1.1',family:4}];const result=await new Promise((resolve,reject)=>lookup(addresses)('example.test',{all:true},(err,value)=>err?reject(err):resolve(value)));assert.deepEqual(result,addresses);
});

test('somente provedores autorizados no servidor podem ser consultados', async () => {
 await assert.rejects(listModels({provider:'openai',base_url:'https://host-nao-autorizado.example/v1',api_key:''}),/não autorizado/i);
});

test('desativa raciocínio somente para DeepSeek V4.1 Flash do CommandCode ao ler folhetos',async()=>{
 const captured=[];const fetcher=async(_url,options)=>{captured.push(JSON.parse(options.body));return new Response(JSON.stringify({choices:[{message:{content:'{}'}}]}));};
 const config={provider:'openai',base_url:'https://api.commandcode.ai/provider/v1',model:'deepseek/deepseek-v4.1-flash',api_key:'test'};
 await readImage(config,'Leia',Buffer.from('x'),'image/jpeg',fetcher);
 await readImage({...config,model:'outro'},'Leia',Buffer.from('x'),'image/jpeg',fetcher);
 await readImage({...config,base_url:'https://example.org/v1'},'Leia',Buffer.from('x'),'image/jpeg',fetcher);
 assert.equal(captured[0].reasoning_effort,'off');assert.equal(captured[1].reasoning_effort,undefined);assert.equal(captured[2].reasoning_effort,undefined);
});

test('lê a resposta em streaming do CommandCode e recusa leitura cortada',async()=>{
 const config={provider:'openai',base_url:'https://api.commandcode.ai/provider/v1',model:'xiaomi/mimo-v2.6-flash',api_key:'test'};
 const sse=(...chunks)=>new Response(new ReadableStream({start(c){for(const item of chunks)c.enqueue(new TextEncoder().encode(item));c.close();}}),{headers:{'content-type':'text/event-stream; charset=utf-8'}});
 const delta=(content,finish=null)=>`data: ${JSON.stringify({choices:[{delta:content?{content}:{reasoning_content:'pensando'},finish_reason:finish}]})}\n\n`;
 let sent;const whole=delta('')+delta('{"pro')+delta('ducts":[]}','stop')+'data: [DONE]\n\n';
 assert.equal(await readImage(config,'Leia',Buffer.from('x'),'image/jpeg',async(_url,options)=>{sent=JSON.parse(options.body);return sse(whole.slice(0,50),whole.slice(50));}),'{"products":[]}');
 assert.equal(sent.stream,true);
 await assert.rejects(readImage(config,'Leia',Buffer.from('x'),'image/jpeg',async()=>sse(delta('{"pro'))),/interrompida/);
 await readImage({...config,base_url:'https://api.openai.com/v1'},'Leia',Buffer.from('x'),'image/jpeg',async(_url,options)=>{sent=JSON.parse(options.body);return new Response(JSON.stringify({choices:[{message:{content:'{}'}}]}));});
 assert.equal(sent.stream,undefined);
});

test('preserva a causa da falha de conexão para os logs do servidor',async()=>{
 const cause=new Error('falha interna'),timeout=new Error('prazo');timeout.name='TimeoutError';
 const read=failure=>readImage({provider:'openai',base_url:'https://example.org/v1',model:'vision'},'Leia',Buffer.from('x'),'image/jpeg',async()=>{throw failure;});
 await assert.rejects(read(cause),error=>error.message==='Não foi possível conectar ao provedor de IA.' && error.cause===cause);
 await assert.rejects(read(timeout),error=>error.message==='Leitura do folheto excedeu o tempo limite.' && error.cause===timeout);
});

test('registra cada leitura de imagem com loja, origem e resposta para revisão', async () => {
 const {audit,auditScope}=await import('./index.js'); const original=audit.record, records=[];
 audit.record=entry=>records.push(entry);
 const config={provider:'openai',base_url:'https://api.example/v1',model:'vision',api_key:'key'};
 const ok=async()=>new Response(JSON.stringify({choices:[{message:{content:'{"products":[]}'}}]})), fail=async()=>new Response('',{status:500});
 try {
  await auditScope.run({store:'tauste'},()=>readImage(config,'Leia',Buffer.from('x'),'image/jpeg',ok,'https://example.org/folheto.jpg'));
  await assert.rejects(readImage(config,'Leia',Buffer.from('y'),'image/png',fail));
  assert.equal(records.length,2);
  assert.deepEqual({...records[0],bytes:records[0].bytes.toString()},{store:'tauste',state:'active',source:'https://example.org/folheto.jpg',model:'vision',prompt:'Leia',bytes:'x',mime:'image/jpeg',response:'{"products":[]}'});
  assert.equal(records[1].store,''); assert.match(records[1].error,/HTTP 500/); assert.equal(records[1].response,undefined);
 } finally { audit.record=original; }
});

test('presets guardam a chave sem expô-la, são aplicados e usados diretamente', async () => {
 const {savePreset,deletePreset,applyPreset,presetConfig}=await import('./index.js');
 const dir=await mkdtemp(join(tmpdir(),'ofertas-ai-'));const path=join(dir,'config.json');
 try {
  await saveConfig({provider:'openai',base_url:'https://example.org/v1',model:'a',api_key:'atual'},path);
  let result=await savePreset({name:'Herdado',base_url:'https://example.org/v1',model:'b',api_key:''},path);
  result=await savePreset({name:'Outro',base_url:'https://another.example/v1',model:'c',api_key:'segredo'},path);
  assert.ok(!JSON.stringify(result).includes('segredo'));assert.deepEqual(result.presets.map(p=>[p.name,p.has_key,p.active]),[['Herdado',true,false],['Outro',true,false]]);
  const outro=result.presets[1];
  assert.equal((await presetConfig(outro.id,path)).api_key,'segredo');
  result=await applyPreset(outro.id,path);assert.equal(result.model,'c');assert.equal(result.provider,'openai');assert.equal(result.presets[1].active,true);
  result=await savePreset({name:'Outro',base_url:'https://another.example/v1',model:'d',api_key:''},path);assert.equal(result.presets.length,2);assert.equal((await presetConfig(outro.id,path)).api_key,'segredo');
  result=await deletePreset(outro.id,path);assert.equal(result.presets.length,1);
  await assert.rejects(applyPreset(outro.id,path),/não encontrado/);
  await assert.rejects(savePreset({name:'Mau',base_url:'http://10.0.0.5:11434/v1',model:'x'},path),/URL/);
 } finally {await rm(dir,{recursive:true,force:true});}
});

test('editar preset altera campos, mantém a chave e acompanha a configuração em uso', async () => {
 const {savePreset,applyPreset,presetConfig}=await import('./index.js');
 const dir=await mkdtemp(join(tmpdir(),'ofertas-ai-'));const path=join(dir,'config.json');
 try {
  await savePreset({name:'A',base_url:'https://example.org/v1',model:'a',api_key:'chave-a'},path);
  const {presets}=await savePreset({name:'B',base_url:'https://another.example/v1',model:'b',api_key:'chave-b'},path);
  const [a]=presets;
  await applyPreset(a.id,path);
  let result=await savePreset({id:a.id,name:'A2',base_url:'https://example.org/v1',model:'a2',api_key:''},path);
  assert.deepEqual(result.presets.map(p=>[p.id===a.id,p.name,p.model,p.active]),[[true,'A2','a2',true],[false,'B','b',false]]);
  assert.equal(result.model,'a2');assert.equal((await presetConfig(a.id,path)).api_key,'chave-a');
  await assert.rejects(savePreset({id:a.id,name:'B',base_url:'https://example.org/v1',model:'x'},path),/Já existe/);
  await assert.rejects(savePreset({id:'nada',name:'C',base_url:'https://example.org/v1',model:'x'},path),/não encontrado/);
  await savePreset({id:a.id,name:'A2',base_url:'https://another.example/v1',model:'a2',api_key:''},path);
  assert.equal((await presetConfig(a.id,path)).api_key,'');
 } finally {await rm(dir,{recursive:true,force:true});}
});
