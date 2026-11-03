import {test} from 'node:test';
import assert from 'node:assert/strict';
import {parseWords, locateName, refineBoxes} from '../ai/ocr.js';
import {Database, createApp} from '../server.js';

const tsv = ['level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext', '1\t1\t0\t0\t0\t0\t0\t0\t1000\t2000\t-1\t', '5\t1\t1\t1\t1\t1\t100\t200\t50\t20\t90\tArroz', '5\t1\t1\t1\t1\t2\t100\t200\t50\t20\t10\tlixo'].join('\n');
const word = (text, top, left) => ({text, box:[top, left, top + 10, left + 40]});

test('converte o TSV do OCR para a escala 0 a 1000 e ignora baixa confiança', () => {
  assert.deepEqual(parseWords(tsv), [{text:'Arroz', box:[100, 100, 110, 150]}]);
});

test('acha o nome do produto, tolera erro de leitura e escolhe a repetição mais perto da IA', () => {
  const words = [word('FEIJÃO', 100, 100), word('PRETO', 100, 145), word('Feijao', 800, 700), word('preto', 800, 745), word('6,99', 300, 300)];
  assert.deepEqual(locateName('Feijão Preto', words, [50, 80, 200, 300]), [100, 100, 110, 185]);
  assert.deepEqual(locateName('Feijão Preto', words, [750, 650, 900, 900]), [800, 700, 810, 785]);
  assert.deepEqual(locateName('Feijao Prefo', [word('Feijao', 100, 100), word('Preto', 100, 145)], null), [100, 100, 110, 185]);
  assert.equal(locateName('Arroz Camil', words, null), null);
  const far = [word('Peito', 100, 100), word('frango', 100, 600)];
  assert.equal(locateName('Peito frango', far, null), null);
});

test('sem casamento mantém a caixa da IA', () => {
  const product = {name:'Arroz Camil', price:10, box:[1, 2, 3, 4]};
  assert.deepEqual(refineBoxes([product], [word('Sabão', 1, 1)]), [product]);
  assert.deepEqual(refineBoxes([product], null), [product]);
});

test('processa o OCR em segundo plano e a API passa a mostrar a caixa refinada', async () => {
  const db = new Database(':memory:');
  const response = JSON.stringify({products:[{name:'Feijão Preto', price:7, box:[1, 1, 900, 900]}]});
  db.recordExtraction({store:'tauste', source:'', model:'m', bytes:Buffer.from('imagem'), mime:'image/jpeg', response});
  const seen = [];
  const server = createApp(db, undefined, {ocr:async bytes => { seen.push(bytes.toString()); return [word('Feijão', 100, 100), word('Preto', 100, 145)]; }});
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  try {
    assert.deepEqual(db.extractions()[0].products[0].box, [1, 1, 900, 900]);
    while (db.pendingOcr()) await new Promise(resolve => setTimeout(resolve, 20));
    assert.deepEqual(seen, ['imagem']);
    assert.deepEqual(db.extractions()[0].products[0].box, [100, 100, 110, 185]);
  } finally { await new Promise(resolve => server.close(resolve)); }
});
