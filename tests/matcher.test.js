import {test} from 'node:test';
import assert from 'node:assert/strict';
import {productKey, similarKey} from '../matcher.js';
import {Database} from '../server.js';

test('agrupa formatos equivalentes sem confundir marcas, variedades e quantidades', () => {
  assert.equal(productKey('Arroz Tio João Tipo 1 pacote 5Kg'), productKey('TIO JOAO arroz 5000 g tipo 1'));
  assert.notEqual(productKey('Arroz Camil 5kg'), productKey('Arroz Tio João 5kg'));
  assert.notEqual(productKey('Arroz Tio João 1kg'), productKey('Arroz Tio João 5kg'));
  assert.notEqual(productKey('Arroz Tio João integral 5kg'), productKey('Arroz Tio João branco 5kg'));
  assert.notEqual(productKey('Leite Marca 1L'), productKey('Leite Marca 1L 12 unidades'));
});
test('histórico mantém os preços separados por mercado e acompanha nomes equivalentes', () => {
  const db = new Database(':memory:');
  db.saveOffers('tauste', [{name:'Arroz Tio João 5kg',price:2000}]);
  db.saveOffers('bom-lugar', [{name:'Arroz Tio Joao pacote 5000g',price:1800}]);
  db.saveOffers('tauste', [{name:'Arroz Tio João 5kg',price:2200}]);
  const offers=db.offers();
  assert.equal(offers[0].product_key,offers[1].product_key);
  assert.deepEqual(offers.find(o=>o.store==='tauste').history.map(h=>h.price),[2000,2200]);
  assert.deepEqual(offers.find(o=>o.store==='bom-lugar').history.map(h=>h.price),[1800]);
  db.close();
});

test('ofertas e histórico reutilizam cadastro único para produtos equivalentes', () => {
  const db = new Database(':memory:');
  try {
    db.saveOffers('tauste',[{name:'Arroz Tio João 5kg',price:2000}]);
    db.saveOffers('bom-lugar',[{name:'Arroz Tio Joao pacote 5000g',price:1800}]);
    const offers=db.offers();
    assert.equal(db.db.prepare('SELECT count(*) AS n FROM products').get().n,1);
    assert.ok(offers[0].product_id); assert.equal(offers[0].product_id,offers[1].product_id);
    assert.ok(db.db.prepare('SELECT product_id FROM price_history').all().every(h=>h.product_id===offers[0].product_id));
    db.saveOffers('tauste',[{name:'Arroz Camil 5kg',price:2300}]);
    assert.equal(db.db.prepare('SELECT count(*) AS n FROM products').get().n,2);
  } finally { db.close(); }
});

test('migração preserva listas, histórico e identifica o produto ao reabrir banco antigo', async () => {
  const {DatabaseSync}=await import('node:sqlite'); const {mkdtempSync,rmSync}=await import('node:fs'); const {tmpdir}=await import('node:os'); const {join}=await import('node:path');
  const dir=mkdtempSync(join(tmpdir(),'ofertas-produto-')), path=join(dir,'banco.sqlite3');
  const legacy=new DatabaseSync(path); legacy.exec(`CREATE TABLE offers(id INTEGER PRIMARY KEY,store TEXT NOT NULL,name TEXT NOT NULL,category TEXT NOT NULL,price INTEGER NOT NULL,previous_price INTEGER,url TEXT,updated TEXT DEFAULT CURRENT_TIMESTAMP,UNIQUE(store,name)); INSERT INTO offers(id,store,name,category,price) VALUES(42,'tauste','Arroz Tio João 5kg','Mercearia',2000); CREATE TABLE lists(id INTEGER PRIMARY KEY,name TEXT NOT NULL); INSERT INTO lists VALUES(1,'Semana'); CREATE TABLE items(list_id INTEGER NOT NULL,offer_id INTEGER NOT NULL,checked INTEGER DEFAULT 0,PRIMARY KEY(list_id,offer_id)); INSERT INTO items VALUES(1,42,1);`); legacy.close();
  let db=new Database(path);
  try {
    const item=db.lists()[0].items[0]; assert.equal(item.id,42); assert.equal(item.checked,1); assert.ok(item.product_id);
    const productId=item.product_id; db.close(); db=new Database(path);
    assert.equal(db.lists()[0].items[0].product_id,productId); assert.equal(db.offers()[0].history[0].price,2000);
    assert.equal(db.db.prepare('SELECT COUNT(*) AS n FROM products').get().n,1);
    assert.equal(db.db.prepare('PRAGMA foreign_key_check').all().length,0);
  } finally {db.close();rmSync(dir,{recursive:true,force:true});}
});

test('reconhece o mesmo produto com erro de leitura ou palavra de ruído sem fundir variantes', () => {
  const base = productKey('Sobrecoxa Temperada Perdigão 1,2kg Asa Fácil');
  assert.equal(similarKey(productKey('Sobrecoxa temperada Perdigão Assa Fácil 1,2 kg - cada'),[productKey('Arroz Camil 5kg'),base]), base);
  assert.equal(similarKey(productKey('Sobrecoxa Temperada Perdigão 1,2kg'),[base]), null);
  assert.equal(similarKey(productKey('Sobrecoxa Temperada Perdigão 2kg Asa Fácil'),[base]), null);
  assert.equal(similarKey(productKey('Chocolate Lacta Laka 80g'),[productKey('Chocolate Lacta Laka e Oreo 80g')]), null);
  assert.equal(similarKey(productKey('Arroz Tio João Tipo 1 5kg'),[productKey('Arroz Tio João Tipo 2 5kg')]), null);
  assert.equal(similarKey(productKey('Shampoo Seda Colágeno 325ml'),[productKey('Condicionador Seda Colágeno 325ml')]), null);
});
test('leituras de folheto com grafias diferentes atualizam a mesma oferta e produto', () => {
  const db = new Database(':memory:');
  try {
    const flyer = {extracted:true,valid_until:'2099-01-01',url:'https://www.instagram.com/p/x/'};
    db.saveOffers('santo-clube',[{...flyer,name:'Sobrecoxa Temperada Perdigão 1,2kg',price:1299}]);
    db.saveOffers('santo-clube',[{...flyer,name:'Sobrecoxa Temperada Perdigao 1.2kg - cada',price:1999,club_price:1299}]);
    db.saveOffers('bom-lugar',[{...flyer,name:'Sobrecoxa Perdigão Temperada 1,2 kg',price:1399}]);
    const offers = db.offers();
    assert.equal(offers.length,2); assert.equal(db.db.prepare('SELECT count(*) n FROM products').get().n,1);
    const santo = offers.find(o => o.store==='santo-clube');
    assert.equal(santo.name,'Sobrecoxa Temperada Perdigão 1,2kg'); assert.equal(santo.price,1999); assert.equal(santo.club_price,1299);
    assert.deepEqual(santo.history.map(h => h.price),[1299,1999]);
    assert.equal(db.db.prepare('SELECT count(*) n FROM product_aliases').get().n,1);
  } finally { db.close(); }
});
test('remove leituras duplicadas antigas do mesmo produto ao abrir o banco', async () => {
  const {mkdtempSync,rmSync}=await import('node:fs'); const {tmpdir}=await import('node:os'); const {join}=await import('node:path');
  const dir=mkdtempSync(join(tmpdir(),'ofertas-dedupe-')), path=join(dir,'banco.sqlite3');
  let db=new Database(path);
  try {
    db.saveOffers('santo-clube',[{name:'Sobrecoxa Temperada Perdigão 1,2kg',price:1299,extracted:true,valid_until:'2099-01-01'}]);
    const {product_id:product,product_key:key}=db.offers()[0];
    db.db.prepare("INSERT INTO offers(store,name,category,price,extracted,valid_until,product_id,product_key,updated) VALUES('santo-clube','Sobrecoxa Temperada Perdigão 1.2kg','Carnes',1999,1,'2099-01-01',?,?,'2000-01-01')").run(product,key);
    const oldId=db.db.prepare("SELECT id FROM offers WHERE price=1999").get().id;
    db.db.exec("DELETE FROM app_settings WHERE key='extracted_offers_deduped'; INSERT INTO lists(id,name) VALUES(1,'L'); INSERT INTO items(list_id,offer_id) VALUES(1,"+oldId+")");
    db.close(); db=new Database(path);
    const offers=db.offers(); assert.equal(offers.length,1); assert.equal(offers[0].price,1299);
    assert.equal(db.lists()[0].items[0].id,offers[0].id);
  } finally { db.close(); rmSync(dir,{recursive:true,force:true}); }
});
test('funde produtos equivalentes já cadastrados ao abrir o banco, preservando histórico e imagem', async () => {
  const {mkdtempSync,rmSync}=await import('node:fs'); const {tmpdir}=await import('node:os'); const {join}=await import('node:path');
  const dir=mkdtempSync(join(tmpdir(),'ofertas-merge-')), path=join(dir,'banco.sqlite3');
  let db=new Database(path);
  try {
    db.saveOffers('tauste',[{name:'Manteiga Lactolar Com Sal 200g',price:1000},{name:'Manteiga Lactolar Sem Sal 200g',price:1100}]);
    const key=productKey('Manteiga Lactofar Com Sal 200g');
    db.db.prepare("INSERT INTO products(product_key,name,category,image_url) VALUES(?,'Manteiga Lactofar Com Sal 200g','Mercearia','https://x/a.jpg')").run(key);
    const other=db.db.prepare('SELECT id FROM products WHERE product_key=?').get(key).id;
    db.db.prepare("INSERT INTO offers(store,name,category,price,extracted,valid_until,product_id,product_key) VALUES('bom-lugar','Manteiga Lactofar Com Sal 200g','Mercearia',900,1,'2099-01-01',?,?)").run(other,key);
    db.db.prepare("INSERT INTO price_history(product_key,product_id,store,condition,price) VALUES(?,?,'bom-lugar','',900)").run(key,other);
    db.db.exec("DELETE FROM app_settings WHERE key='similar_products_merged'");
    db.close(); db=new Database(path);
    const offers=db.offers(), target=offers.find(o => o.store==='tauste' && o.name==='Manteiga Lactolar Com Sal 200g').product_id;
    assert.equal(db.db.prepare('SELECT count(*) n FROM products').get().n,2);
    const bom=offers.find(o => o.store==='bom-lugar'); assert.equal(bom.product_id,target); assert.deepEqual(bom.history.map(h => h.price),[900]);
    assert.equal(db.db.prepare('SELECT image_url FROM products WHERE id=?').get(target).image_url,'https://x/a.jpg');
    assert.equal(db.db.prepare('SELECT product_id FROM product_aliases WHERE alias=?').get(key).product_id,target);
    assert.equal(db.db.prepare('PRAGMA foreign_key_check').all().length,0);
  } finally { db.close(); rmSync(dir,{recursive:true,force:true}); }
});
