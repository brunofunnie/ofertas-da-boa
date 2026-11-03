import {test} from 'node:test';
import assert from 'node:assert/strict';
import {Database, createApp} from '../server.js';

test('API de leituras lista extrações interpretadas com caixas e serve a imagem só para administradores', async () => {
  const db = new Database(':memory:');
  const response = '```json\n' + JSON.stringify({valid_from:'2026-10-01',valid_until:'2026-10-31',products:[{name:'Arroz 5kg',price:19.9,club_price:17.9,price_unit:'un',box:[100,50,300,450]},{name:'Batata',price:4.5,price_unit:'kg',box:[1,2,3]},{name:'Lixo',price:'x'}]}) + '\n```';
  db.recordExtraction({store:'tauste',source:'https://example.org/f.jpg',model:'vision',bytes:Buffer.from('imagem'),mime:'image/jpeg',response});
  db.recordExtraction({store:'bom-lugar',source:'',model:'vision',bytes:Buffer.from('imagem'),mime:'image/jpeg',error:'HTTP 500'});
  db.recordExtraction({store:'bom-lugar',source:'',model:'vision',bytes:Buffer.from('outra'),mime:'image/png',response:'não é json'});
  assert.equal(db.db.prepare('SELECT count(*) n FROM extraction_images').get().n, 2);
  let admin = true;
  const server = createApp(db,undefined,{resolveUser:()=>admin ? {sub:'admin',email:'a@b.c',name:'Admin',admin:true} : null}); await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const get = path => fetch(`http://127.0.0.1:${server.address().port}${path}`);
  try {
    const all = (await (await get('/api/admin/extractions')).json()).extractions;
    assert.deepEqual(all.map(e => e.store), ['bom-lugar','bom-lugar','tauste']);
    assert.equal(all[0].invalid, true); assert.equal(all[1].error, 'HTTP 500'); assert.deepEqual(all[1].products, []);
    const first = all[2];
    assert.equal(first.valid_until, '2026-10-31'); assert.equal(first.source, 'https://example.org/f.jpg');
    assert.deepEqual(first.products, [{name:'Arroz 5kg',price:19.9,club_price:17.9,price_unit:'un',box:[100,50,300,450]},{name:'Batata',price:4.5,club_price:null,price_unit:'kg',box:null},{name:'Lixo',price:null,club_price:null,price_unit:'un',box:null}]);
    const filtered = (await (await get('/api/admin/extractions?store=tauste')).json()).extractions; assert.equal(filtered.length, 1);
    assert.equal((await get('/api/admin/extractions?store=nada')).status, 400);
    const older = (await (await get(`/api/admin/extractions?before=${all[0].id}`)).json()).extractions; assert.equal(older.length, 2);
    const image = await get(`/api/admin/extraction-image/${first.image_hash}`);
    assert.equal(image.status, 200); assert.equal(image.headers.get('content-type'), 'image/jpeg'); assert.equal(await image.text(), 'imagem');
    assert.equal((await get(`/api/admin/extraction-image/${'0'.repeat(64)}`)).status, 404);
    admin = false;
    assert.equal((await get('/api/admin/extractions')).status, 401);
    assert.equal((await get(`/api/admin/extraction-image/${first.image_hash}`)).status, 401);
  } finally { await new Promise(resolve => server.close(resolve)); db.close(); }
});

test('leituras antigas e suas imagens são descartadas após 30 dias', () => {
  const db = new Database(':memory:');
  try {
    db.recordExtraction({store:'tauste',bytes:Buffer.from('velha'),mime:'image/jpeg',response:'{}'});
    db.db.exec("UPDATE extraction_log SET created_at=datetime('now','-31 days')");
    db.recordExtraction({store:'tauste',bytes:Buffer.from('nova'),mime:'image/jpeg',response:'{}'});
    assert.equal(db.extractions().length, 1); assert.equal(db.db.prepare('SELECT count(*) n FROM extraction_images').get().n, 1);
  } finally { db.close(); }
});

const flyer = (products, until = '2099-01-01') => JSON.stringify({valid_from:'2026-01-01',valid_until:until,products});
test('leitura em auditoria esconde os preços no site e a aprovação de outra leitura substitui a anterior', () => {
  const db = new Database(':memory:');
  try {
    const bytes = Buffer.from('folheto');
    const a = db.recordExtraction({store:'tauste',source:'https://example.org/f.jpg',model:'m1',prompt:'Leia',bytes,mime:'image/jpeg',response:flyer([{name:'Arroz Camil 5kg',price:20},{name:'Feijão Camil 1kg',price:8}])});
    db.saveOffers('tauste',[{name:'Arroz Camil 5kg',price:2000,extracted:true,valid_until:'2099-01-01',extraction_id:a},{name:'Feijão Camil 1kg',price:800,extracted:true,valid_until:'2099-01-01',extraction_id:a},{name:'Leite 1L',price:500}]);
    assert.equal(db.offers().length, 3);
    db.setExtractionState(a,'audit');
    assert.deepEqual(db.offers().map(o => o.name), ['Leite 1L']); assert.equal(db.search('arroz').length, 0);
    assert.equal(db.setExtractionState(a,'active').saved, 2); assert.equal(db.offers().length, 3);
    const b = db.recordExtraction({store:'tauste',state:'audit',source:'https://example.org/f.jpg',model:'m2',prompt:'Leia',bytes,mime:'image/jpeg',response:flyer([{name:'Arroz Camil 5kg',price:19.5}])});
    assert.equal(db.offers().find(o => o.name === 'Arroz Camil 5kg').price, 2000);
    assert.deepEqual(db.setExtractionState(b,'active'), {state:'active',saved:1});
    assert.deepEqual(db.offers().map(o => [o.name,o.price]).sort(), [['Arroz Camil 5kg',1950],['Leite 1L',500]]);
    assert.deepEqual(db.extractions().map(e => [e.id,e.state]), [[b,'active'],[a,'replaced']]);
    assert.throws(() => db.setExtractionState(999,'audit'), /não encontrada/); assert.throws(() => db.setExtractionState(b,'x'), /inválido/);
  } finally { db.close(); }
});
test('nova leitura da mesma imagem e modelo substitui a anterior e herda a auditoria', () => {
  const db = new Database(':memory:');
  try {
    const bytes = Buffer.from('folheto'), entry = {store:'tauste',model:'m1',prompt:'Leia',bytes,mime:'image/jpeg',response:flyer([{name:'Arroz Camil 5kg',price:20}])};
    const a = db.recordExtraction(entry); db.setExtractionState(a,'active');
    const b = db.recordExtraction(entry);
    assert.deepEqual(db.extractions().map(e => [e.id,e.state]), [[b,'active']]);
    assert.equal(db.db.prepare('SELECT extraction_id FROM offers').get().extraction_id, b);
    db.setExtractionState(b,'audit');
    const c = db.recordExtraction(entry); assert.deepEqual(db.extractions().map(e => [e.id,e.state]), [[c,'audit']]); assert.equal(db.offers().length, 0);
    db.setExtractionState(c,'active');
    const rerun = db.recordExtraction({...entry,model:'m2',state:'audit'}); assert.equal(db.offers().length, 1);
    const again = db.recordExtraction({...entry,model:'m2',state:'audit'});
    assert.deepEqual(db.extractions().map(e => [e.id,e.state]).sort((x,y) => x[0]-y[0]), [[c,'active'],[again,'audit']]); assert.notEqual(rerun, again);
  } finally { db.close(); }
});
test('reexecução pela API grava uma leitura em auditoria com o outro modelo sem alterar as ofertas', async () => {
  const db = new Database(':memory:');
  const bytes = Buffer.from('folheto');
  const a = db.recordExtraction({store:'tauste',source:'https://example.org/f.jpg',model:'m1',prompt:'Leia o folheto',bytes,mime:'image/jpeg',response:flyer([{name:'Arroz Camil 5kg',price:20}])});
  db.saveOffers('tauste',[{name:'Arroz Camil 5kg',price:2000,extracted:true,valid_until:'2099-01-01',extraction_id:a}]);
  const calls = [];
  let release; const held = new Promise(resolve => { release = resolve; });
  const aiFetcher = async (url, options) => { const body = JSON.parse(options.body); calls.push({url:String(url),model:body.model,prompt:body.messages[0].content[0].text,image:body.messages[0].content[1].image_url.url}); await held; return new Response(JSON.stringify({choices:[{message:{content:flyer([{name:'Arroz Camil 5kg',price:18}])}}]})); };
  const server = createApp(db,undefined,{resolveUser:()=>({sub:'admin',email:'a@b.c',name:'Admin',admin:true}),aiFetcher,aiConfigPath:'/nonexistent/ai-config.json'}); await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const post = (path, data) => fetch(`http://127.0.0.1:${server.address().port}${path}`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)});
  try {
    assert.equal((await post('/api/admin/extraction/rerun', {id:a,provider:'openai',base_url:'https://api.openai.com/v1',model:'gpt-vision'})).status, 202);
    assert.equal(db.extractions().length, 1);
    const rerunning = async () => (await (await fetch(`http://127.0.0.1:${server.address().port}/api/admin/extractions`)).json()).rerunning;
    assert.deepEqual(await rerunning(), [a]);
    assert.equal((await post('/api/admin/extraction/rerun', {id:a,provider:'openai',base_url:'https://api.openai.com/v1',model:'gpt-vision'})).status, 409);
    release(); while (db.extractions().length < 2) await new Promise(resolve => setTimeout(resolve, 5));
    while ((await rerunning()).length) await new Promise(resolve => setTimeout(resolve, 5));
    assert.deepEqual(calls, [{url:'https://api.openai.com/v1/chat/completions',model:'gpt-vision',prompt:'Leia o folheto',image:`data:image/jpeg;base64,${bytes.toString('base64')}`}]);
    const runs = db.extractions(); assert.deepEqual(runs.map(r => [r.model,r.state,r.source]), [['gpt-vision','audit','https://example.org/f.jpg'],['m1','active','https://example.org/f.jpg']]);
    assert.equal(db.offers()[0].price, 2000);
    assert.equal((await post('/api/admin/extraction/rerun', {id:a,provider:'openai',base_url:'https://api.openai.com/v1',model:''})).status, 400);
    assert.equal((await post('/api/admin/extraction/rerun', {id:999,provider:'openai',base_url:'https://api.openai.com/v1',model:'x'})).status, 404);
    const approve = await post('/api/admin/extraction/state', {id:runs[0].id,state:'active'});
    assert.deepEqual(await approve.json(), {state:'active',saved:1}); assert.equal(db.offers()[0].price, 1800);
    assert.equal((await post('/api/admin/extraction/state', {id:runs[0].id,state:'bogus'})).status, 400);
  } finally { await new Promise(resolve => server.close(resolve)); db.close(); }
});
test('ofertas lidas de uma imagem ficam ligadas à leitura registrada', async () => {
  const {readImageLogged, auditScope} = await import('../ai/index.js');
  const db = new Database(':memory:');
  const server = createApp(db,undefined,{resolveUser:()=>null});
  try {
    const fetcher = async () => new Response(JSON.stringify({choices:[{message:{content:flyer([{name:'Arroz Camil 5kg',price:20}])}}]}));
    const result = await auditScope.run({store:'tauste'}, () => readImageLogged({provider:'openai',base_url:'https://api.openai.com/v1',model:'m1',api_key:''},'Leia',Buffer.from('img'),'image/jpeg',fetcher,'https://example.org/f.jpg'));
    assert.equal(result.extraction_id, db.extractions()[0].id);
    db.saveOffers('tauste',[{name:'Arroz Camil 5kg',price:2000,extracted:true,valid_until:'2099-01-01',extraction_id:result.extraction_id}]);
    assert.equal(db.offers()[0].extraction_id, result.extraction_id);
  } finally { server.close(); db.close(); }
});
test('refresh reaproveita a leitura aprovada de outro modelo sem chamar a IA', async () => {
  const {readImageLogged, auditScope} = await import('../ai/index.js');
  const db = new Database(':memory:'), server = createApp(db,undefined,{resolveUser:()=>null});
  try {
    const bytes = Buffer.from('img'), config = {provider:'openai',base_url:'https://api.openai.com/v1',model:'padrao',api_key:''}; let calls = 0;
    const fetcher = async () => { calls++; return new Response(JSON.stringify({choices:[{message:{content:flyer([{name:'Arroz Camil 5kg',price:20}])}}]})); };
    db.recordExtraction({store:'tauste',model:'padrao',prompt:'Leia',bytes,mime:'image/jpeg',response:flyer([{name:'Arroz Camil 5kg',price:30}])});
    const approved = db.recordExtraction({store:'tauste',state:'audit',model:'outro',prompt:'Leia',bytes,mime:'image/jpeg',response:flyer([{name:'Arroz Camil 5kg',price:19}])});
    db.setExtractionState(approved,'active');
    const refresh = await auditScope.run({store:'tauste'}, () => readImageLogged(config,'Leia',bytes,'image/jpeg',fetcher));
    assert.equal(calls, 0); assert.equal(refresh.extraction_id, approved); assert.match(refresh.text, /19/);
    await auditScope.run({store:'tauste',state:'audit'}, () => readImageLogged(config,'Leia',bytes,'image/jpeg',fetcher));
    assert.equal(calls, 1); assert.equal(db.offers()[0].price, 1900);
    await auditScope.run({store:'tauste'}, () => readImageLogged(config,'Leia',Buffer.from('nova'),'image/jpeg',fetcher)); assert.equal(calls, 2);
  } finally { server.close(); db.close(); }
});
test('oferta em auditoria some do site mas continua na aba Produtos', () => {
  const db = new Database(':memory:');
  try {
    const id = db.recordExtraction({store:'tauste',model:'m1',prompt:'Leia',bytes:Buffer.from('x'),mime:'image/jpeg',response:flyer([{name:'Arroz Camil 5kg',price:20}])});
    db.saveOffers('tauste',[{name:'Arroz Camil 5kg',price:2000,extracted:true,valid_until:'2099-01-01',extraction_id:id}]);
    db.setExtractionState(id,'audit');
    assert.equal(db.offers().length, 0);
    assert.deepEqual(db.catalog().flatMap(p => p.offers.map(o => o.price)), [2000]);
  } finally { db.close(); }
});
test('imagem repetida não volta para a IA e imagem reprovada fica bloqueada, inclusive no fetch forçado', async () => {
  const {readImageLogged, auditScope} = await import('../ai/index.js');
  const db = new Database(':memory:'), server = createApp(db,undefined,{resolveUser:()=>null});
  try {
    const bytes = Buffer.from('img'), config = {provider:'openai',base_url:'https://api.openai.com/v1',model:'m1',api_key:''}; let calls = 0;
    const fetcher = async () => { calls++; return new Response(JSON.stringify({choices:[{message:{content:flyer([{name:'Arroz Camil 5kg',price:20}])}}]})); };
    const read = (scope = {store:'tauste'}) => auditScope.run(scope, () => readImageLogged(config,'Leia',bytes,'image/jpeg',fetcher));
    const first = await read(); const again = await read();
    assert.equal(calls, 1); assert.equal(again.extraction_id, first.extraction_id); assert.equal(db.extractions().length, 1);
    await auditScope.run({store:'bom-lugar'}, () => readImageLogged(config,'Leia',bytes,'image/jpeg',fetcher)); assert.equal(calls, 2);
    db.saveOffers('tauste',[{name:'Arroz Camil 5kg',price:2000,extracted:true,valid_until:'2099-01-01',extraction_id:first.extraction_id}]);
    assert.equal(db.setExtractionState(first.extraction_id,'rejected').state, 'rejected');
    assert.equal(db.offers().length, 0);
    const blocked = await read();
    assert.equal(calls, 2); assert.equal(blocked.extraction_id, null); assert.deepEqual(JSON.parse(blocked.text).products, []);
    db.db.exec("UPDATE extraction_log SET created_at=datetime('now','-40 days') WHERE state='rejected'");
    db.recordExtraction({store:'tauste',model:'x',bytes:Buffer.from('outra'),mime:'image/jpeg',response:'{}'});
    assert.equal((await read()).extraction_id, null); assert.equal(calls, 2);
    await read({store:'tauste',state:'audit'}); assert.equal(calls, 3);
    const rerun = db.extractions({store:'tauste'}).find(r => r.state === 'audit').id;
    assert.equal(db.setExtractionState(rerun,'active').saved, 1); assert.equal(db.offers().length, 1);
    assert.equal((await read()).extraction_id, rerun); assert.equal(calls, 3);
  } finally { server.close(); db.close(); }
});
test('leitura com falha não substitui a anterior e resposta inválida volta para a IA', async () => {
  const db = new Database(':memory:');
  try {
    const entry = {store:'tauste',model:'m1',bytes:Buffer.from('x'),mime:'image/jpeg'};
    const good = db.recordExtraction({...entry,state:'audit',response:flyer([{name:'Arroz Camil 5kg',price:20}])});
    db.recordExtraction({...entry,state:'audit',error:'HTTP 500'});
    assert.ok(db.extractions().some(r => r.id === good));
    const other = {...entry,bytes:Buffer.from('y')};
    db.recordExtraction({...other,response:'não é json'});
    assert.equal(db.reusableExtraction(other), null);
  } finally { db.close(); }
});
test('reprovar troca o original por uma amostra, mantém o bloqueio pelo SHA e impede reexecução', async () => {
  const sharp = (await import('sharp')).default;
  const bytes = await sharp({create:{width:1600,height:800,channels:3,background:'#c33'}}).png().toBuffer();
  const db = new Database(':memory:');
  const entry = {store:'tauste',model:'m1',prompt:'Leia',bytes,mime:'image/png',response:flyer([{name:'Arroz Camil 5kg',price:20}])};
  const a = db.recordExtraction(entry), b = db.recordExtraction({...entry,model:'m2',state:'audit'});
  const server = createApp(db,undefined,{resolveUser:()=>({sub:'admin',email:'a@b.c',name:'Admin',admin:true})}); await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const post = (path, data) => fetch(`http://127.0.0.1:${server.address().port}${path}`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)}).then(async r => ({status:r.status,body:await r.json()}));
  try {
    assert.equal((await post('/api/admin/extraction/state',{id:b,state:'rejected'})).body.degraded, false);
    assert.equal(db.extractions()[0].degraded, false);
    assert.equal((await post('/api/admin/extraction/state',{id:a,state:'rejected'})).body.degraded, true);
    const hash = db.extractions()[0].image_hash, image = db.extractionImage(hash), meta = await sharp(Buffer.from(image.bytes)).metadata();
    assert.equal(image.mime, 'image/jpeg'); assert.equal(meta.width, 480); assert.equal(meta.height, 240); assert.ok(image.bytes.length < bytes.length || meta.format === 'jpeg');
    assert.ok(db.extractions().every(e => e.degraded)); assert.equal(db.reusableExtraction({store:'tauste',bytes}).id, null);
    assert.equal((await post('/api/admin/extraction/rerun',{id:a,provider:'openai',base_url:'https://api.openai.com/v1',model:'x'})).status, 400);
    assert.equal((await post('/api/admin/extraction/state',{id:a,state:'rejected'})).body.degraded, false);
  } finally { await new Promise(resolve => server.close(resolve)); db.close(); }
});
