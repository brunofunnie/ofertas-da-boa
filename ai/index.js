import {readFile, mkdir, writeFile, rename, unlink} from 'node:fs/promises';
import {dirname} from 'node:path';
import {randomUUID} from 'node:crypto';
import {isIP} from 'node:net';
import {AsyncLocalStorage} from 'node:async_hooks';
import {isPublicAddress, outboundAgent} from './network.js';

// Registro de leituras para revisão; o servidor substitui record e define a loja via auditScope.run(storeId, fn).
export const audit = {record() {}};
export const auditScope = new AsyncLocalStorage();
const defaultPath = () => process.env.AI_CONFIG_PATH || '.local/ai-config.json';
const defaults = () => ({provider:'gemini',gemini:{model:'gemini-2.5-flash',api_key:''},openai:{base_url:'https://api.openai.com/v1',model:'',api_key:''}});
async function configFile(path = defaultPath()) {
  try {return {...defaults(), ...JSON.parse(await readFile(path,'utf8'))};}
  catch (error) {if(error.code === 'ENOENT')return defaults();throw Error('Não foi possível ler a configuração de IA.');}
}
function baseUrl(value) {
  let url; try {url = new URL(value);} catch {throw Error('URL do provedor inválida.');}
  const host = url.hostname.replace(/^\[|\]$/g, '');
  if (url.protocol !== 'https:' || url.username || url.password || url.search || url.hash || (isIP(host) && !isPublicAddress(host)) || host === 'localhost' || host.endsWith('.localhost')) throw Error('URL do provedor inválida ou destino não permitido.');
  const allowed = ['api.openai.com','api.commandcode.ai', ...(process.env.AI_ALLOWED_HOSTS || '').split(',').map(value => value.trim().toLowerCase()).filter(Boolean)];
  if (!allowed.includes(url.host.toLowerCase())) throw Error('Provedor de IA não autorizado no servidor.');
  return url.href.replace(/\/+$/, '');
}
function clean(value, label, max = 500) {
  if(typeof value !== 'string' || value.length > max || /[\x00-\x1f\x7f]/.test(value)) throw Error(`${label} inválido.`);
  return value.trim();
}
export async function saveConfig(input, path = defaultPath()) {
  if (!['gemini','openai'].includes(input.provider)) throw Error('Provedor inválido.');
  const config = await configFile(path), provider = input.provider;
  const model = clean(input.model, 'Modelo', 200);
  if (!model) throw Error('Informe o modelo.');
  const key = clean(input.api_key ?? '', 'Chave', 2000);
  const previous = config[provider] || defaults()[provider];
  if (provider === 'openai') {
    const url = baseUrl(clean(input.base_url, 'URL'));
    config.openai = {base_url:url,model,api_key:key || (previous.base_url === url ? previous.api_key : '')};
  } else config.gemini = {model,api_key:key || previous.api_key || ''};
  config.provider = provider;
  await writeConfig(config, path);
  return publicConfig(path);
}
async function writeConfig(config, path) {
  const temp = `${path}.${randomUUID()}.tmp`;
  try {await mkdir(dirname(path),{recursive:true,mode:0o700});await writeFile(temp,JSON.stringify(config,null,2),{mode:0o600,flag:'wx'});await rename(temp,path);}
  catch {await unlink(temp).catch(()=>{});throw Error('Não foi possível salvar a configuração de IA.');}
}
export async function savePreset(input, path = defaultPath()) {
  const config = await configFile(path), presets = config.presets || [];
  const name = clean(input.name, 'Nome', 80), url = baseUrl(clean(input.base_url, 'URL')), model = clean(input.model, 'Modelo', 200), key = clean(input.api_key ?? '', 'Chave', 2000);
  if (!name || !model) throw Error('Informe o nome e o modelo do preset.');
  const editing = input.id ? presets.find(preset => preset.id === input.id) : null;
  if (input.id && !editing) throw Error('Preset não encontrado.');
  const sameName = presets.find(preset => preset.name === name);
  if (editing && sameName && sameName !== editing) throw Error('Já existe um preset com esse nome.');
  const previous = editing || sameName;
  const inUse = config.provider === 'openai' && previous?.base_url === config.openai.base_url && previous?.model === config.openai.model;
  const inherited = [previous, config.openai].find(item => item?.base_url === url)?.api_key || '';
  const preset = {id:previous?.id || randomUUID(), name, base_url:url, model, api_key:key || inherited};
  config.presets = previous ? presets.map(item => item === previous ? preset : item) : [...presets, preset];
  if (inUse) config.openai = {base_url:url, model, api_key:preset.api_key};
  await writeConfig(config, path);
  return publicConfig(path);
}
export async function deletePreset(id, path = defaultPath()) {
  const config = await configFile(path);
  config.presets = (config.presets || []).filter(preset => preset.id !== id);
  await writeConfig(config, path);
  return publicConfig(path);
}
async function findPreset(id, path) {
  const preset = ((await configFile(path)).presets || []).find(item => item.id === id);
  if (!preset) throw Error('Preset não encontrado.');
  return preset;
}
export async function applyPreset(id, path = defaultPath()) {
  const {base_url, model, api_key} = await findPreset(id, path), config = await configFile(path);
  config.provider = 'openai'; config.openai = {base_url:baseUrl(base_url), model, api_key};
  await writeConfig(config, path);
  return publicConfig(path);
}
export async function presetConfig(id, path = defaultPath()) {
  const {base_url, model, api_key} = await findPreset(id, path);
  return {provider:'openai', base_url:baseUrl(base_url), model, api_key};
}
export async function activeConfig(path = defaultPath()) {
  const config=await configFile(path); const selected=config[config.provider];
  return {provider:config.provider,...selected,api_key:selected.api_key || (config.provider === 'gemini' ? process.env.GEMINI_API_KEY || '' : '')};
}
export async function publicConfig(path = defaultPath()) {
  const config=await configFile(path); const selected=config[config.provider];
  return {presets:(config.presets || []).map(({id,name,base_url,model,api_key})=>({id,name,base_url,model,has_key:!!api_key,active:config.provider==='openai' && base_url===config.openai.base_url && model===config.openai.model})),provider:config.provider,model:selected.model,base_url:config.openai.base_url,has_key:!!(selected.api_key || (config.provider === 'gemini' && process.env.GEMINI_API_KEY)),gemini:{model:config.gemini.model,has_key:!!(config.gemini.api_key || process.env.GEMINI_API_KEY)},openai:{model:config.openai.model,base_url:config.openai.base_url,has_key:!!config.openai.api_key}};
}
export async function listModels(config, fetcher = fetch) {
  const isGemini=config.provider==='gemini';
  if (isGemini && !config.api_key) throw Error('Informe a chave do Gemini.');
  const url=isGemini ? 'https://generativelanguage.googleapis.com/v1beta/models' : `${baseUrl(config.base_url)}/models`;
  let res; try {res=await fetcher(url,{headers:isGemini ? {'x-goog-api-key':config.api_key} : (config.api_key ? {Authorization:`Bearer ${config.api_key}`} : {}),signal:AbortSignal.timeout(15000),redirect:'error',dispatcher:outboundAgent});}catch {throw Error('Não foi possível consultar os modelos.');}
  if (!res.ok) throw Error(`Não foi possível consultar os modelos (HTTP ${res.status}).`);
  let data; try {data=await res.json();} catch {throw Error('Lista de modelos inválida.');} const entries=isGemini ? data.models : data.data;
  if(!Array.isArray(entries)) throw Error('Lista de modelos inválida.');
  return entries.map(x=>isGemini ? x.name?.replace(/^models\//,'') : x.id).filter(x=>typeof x==='string' && x.length<=200).slice(0,1000);
}
export async function readImage(...args) { return (await readImageLogged(...args)).text; }
export async function readImageLogged(config, prompt, bytes, mimeType, fetcher = fetch, source = '') {
  const scope=auditScope.getStore() || {};
  const entry={store:scope.store || '',state:scope.state || 'active',source,model:config.model || '',prompt,bytes,mime:mimeType};
  // Imagem já conhecida (pelo SHA) não volta para a IA; só a reexecução manual, em auditoria, força nova leitura.
  const known=entry.state === 'audit' ? null : audit.reuse?.(entry);
  if (known) return {text:known.response, extraction_id:known.id};
  try { const text=await requestImage(config, prompt, bytes, mimeType, fetcher); const extraction_id=audit.record({...entry,response:text}) ?? null; return {text, extraction_id}; }
  catch (error) { audit.record({...entry,error:error.message}); throw error; }
}
async function requestImage(config, prompt, bytes, mimeType, fetcher) {
  const gemini=config.provider==='gemini';
  if (gemini && !config.api_key) throw Error('Configure a chave do Gemini para ler os folhetos.');
  const headers={'content-type':'application/json',...(gemini?{'x-goog-api-key':config.api_key}:config.api_key?{Authorization:`Bearer ${config.api_key}`}:{})};
  const url=gemini ? `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(config.model)}:generateContent` : `${baseUrl(config.base_url)}/chat/completions`;
  const body=gemini ? {contents:[{parts:[{text:prompt},{inlineData:{mimeType,data:bytes.toString('base64')}}]}],generationConfig:{responseMimeType:'application/json',temperature:0}} : {model:config.model,messages:[{role:'user',content:[{type:'text',text:prompt},{type:'image_url',image_url:{url:`data:${mimeType};base64,${bytes.toString('base64')}`}}]}]};
  const commandCode=!gemini && new URL(url).hostname==='api.commandcode.ai';
  // Este modelo no CommandCode aceita 'off' e pode exceder o prazo ao raciocinar sobre folhetos.
  if (commandCode && config.model==='deepseek/deepseek-v4.1-flash') body.reasoning_effort='off';
  // Sem stream o gateway do CommandCode desiste em ~125s; o mimo raciocina de 3 a 5 minutos em folhetos cheios.
  if (commandCode) body.stream=true;
  const timedOut=error=>error.name==='TimeoutError' ? new Error('Leitura do folheto excedeu o tempo limite.',{cause:error}) : error;
  let response;try {response=await fetcher(url,{method:'POST',headers,body:JSON.stringify(body),signal:AbortSignal.timeout(360000),redirect:'error',dispatcher:outboundAgent});}catch (error) {if(error.name==='TimeoutError')throw timedOut(error);throw new Error('Não foi possível conectar ao provedor de IA.',{cause:error});}
  if(response.status===429)throw Error(`Limite de requisições do ${gemini?'Gemini':'provedor de IA'} atingido. Tente novamente mais tarde.`);
  if(!response.ok)throw Error(`Leitura do folheto indisponível (HTTP ${response.status}).`);
  let text;
  try {
    if(response.headers.get('content-type')?.includes('text/event-stream'))text=await streamedText(response);
    else {let result;try {result=await response.json();} catch (error) {if(error.name==='TimeoutError')throw error;throw Error('Resposta inválida do provedor de IA.');}text=gemini?result.candidates?.[0]?.content?.parts?.map(p=>p.text || '').join(''):result.choices?.[0]?.message?.content;}
  } catch (error) {throw timedOut(error);}
  if(typeof text !== 'string' || !text.trim())throw Error('Leitura do folheto não retornou dados.');
  return text;
}
async function streamedText(response) {
  const decoder=new TextDecoder();let buffer='',text='',finished=false;
  for await (const chunk of response.body) {
    buffer+=decoder.decode(chunk,{stream:true});
    const lines=buffer.split('\n');buffer=lines.pop();
    for (const line of lines) {
      const data=line.startsWith('data:') ? line.slice(5).trim() : '';
      if(!data || data==='[DONE]')continue;
      let event;try {event=JSON.parse(data);} catch {continue;}
      const choice=event.choices?.[0];
      text+=choice?.delta?.content || '';
      finished||=!!choice?.finish_reason;
    }
  }
  // Conexão encerrada no meio deixaria um JSON cortado parecendo leitura válida.
  if(!finished)throw Error('Leitura do folheto interrompida pelo provedor.');
  return text;
}
export async function modelConfig(input, path = defaultPath()) {
  const saved=await configFile(path);
  if(!['gemini','openai'].includes(input.provider))throw Error('Provedor inválido.');
  const previous=saved[input.provider]; const key=clean(input.api_key ?? '', 'Chave', 2000);
  if(input.provider==='gemini')return {provider:'gemini',api_key:key || previous.api_key || process.env.GEMINI_API_KEY || ''};
  const url=baseUrl(clean(input.base_url,'URL'));
  return {provider:'openai',base_url:url,api_key:key || (url===previous.base_url ? previous.api_key : '')};
}
