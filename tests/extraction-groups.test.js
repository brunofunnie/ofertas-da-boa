import {test} from 'node:test';
import assert from 'node:assert/strict';
import {groupExtractions, defaultRun} from '../src/extraction-groups.js';

const run = (id, store, image_hash, products = 0, error = null) => ({id, store, image_hash, source:'', error, products:Array(products).fill({name:'x'})});
test('separa imagens sem preços e agrupa por supermercado', () => {
  const result = groupExtractions([run(5,'a','1',0,'falhou'),run(4,'a','1',3),run(3,'a','2'),run(2,'b','3',0,'falhou'),run(1,'b','4',2)]);
  assert.deepEqual(result.priced.map(s => [s.store,s.images.map(i => i.runs.map(r => r.id))]), [['a',[[5,4]]],['b',[[1]]]]);
  assert.deepEqual(result.empty.map(s => [s.store,s.images.length]), [['a',1],['b',1]]);
  assert.equal(result.pricedCount, 2); assert.equal(result.emptyCount, 2);
});
test('a mesma imagem em lojas diferentes não se mistura', () => {
  assert.equal(groupExtractions([run(2,'a','1',1),run(1,'b','1',1)]).pricedCount, 2);
});
test('abre a leitura mais recente com preços em vez de uma falha', () => {
  assert.equal(defaultRun([run(3,'a','1',0,'falhou'),run(2,'a','1',4),run(1,'a','1',5)]).id, 2);
  assert.equal(defaultRun([run(2,'a','1',0,'falhou'),run(1,'a','1')]).id, 2);
});

import {today, isDay, readingDay, runsOfDay, imagesPerDay, monthGrid, shiftMonth} from '../src/extraction-groups.js';

test('só aceita dia válido vindo da URL', () => {
  assert.equal(isDay('2026-11-02'), true);
  for (const value of ['2026-13-40', '2026-11', 'ontem', '']) assert.equal(isDay(value), false);
});
const at = (id, image_hash, created_at) => ({...run(id,'a',image_hash,1), created_at});
test('o dia da leitura segue o horário de Brasília', () => {
  assert.equal(readingDay('2026-11-02 02:59:59'), '2026-11-01');
  assert.equal(readingDay('2026-11-02 03:00:00'), '2026-11-02');
  assert.equal(today(new Date('2026-11-02T02:00:00Z')), '2026-11-01');
});
test('o dia mostra a imagem com todas as suas leituras e a contagem é por imagem', () => {
  const runs = [at(3,'1','2026-11-01 15:00:00'),at(2,'1','2026-10-30 15:00:00'),at(1,'2','2026-10-30 16:00:00')];
  assert.deepEqual(runsOfDay(runs,'2026-11-01').map(r => r.id), [3,2]);
  assert.deepEqual(runsOfDay(runs,'2026-10-30').map(r => r.id), [3,2,1]);
  assert.deepEqual(runsOfDay(runs,'2026-10-29'), []);
  assert.deepEqual([...imagesPerDay([...runs,at(0,'1','2026-10-30 17:00:00')])], [['2026-11-01',1],['2026-10-30',2]]);
});
test('monta o mês e navega entre anos', () => {
  const nov = monthGrid('2026-11'); assert.equal(nov.blanks, 0); assert.equal(nov.days.length, 30); assert.equal(nov.days[29], '2026-11-30');
  assert.equal(monthGrid('2028-02').days.length, 29); assert.equal(monthGrid('2026-12').blanks, 2);
  assert.equal(shiftMonth('2026-01',-1), '2025-12'); assert.equal(shiftMonth('2026-12',1), '2027-01');
});

import {clampPan, zoomPan, centerPan, projectBox} from '../src/extraction-groups.js';
test('janela de zoom mantém o centro e deixa passar só meia janela além da imagem', () => {
  assert.deepEqual(clampPan({x:9,y:-9},1), {x:.5,y:-.5});
  assert.deepEqual(clampPan({x:-9,y:9},2), {x:-1.5,y:.5});
  assert.deepEqual(zoomPan({x:0,y:0},1,2), {x:-.5,y:-.5});
  assert.deepEqual(zoomPan({x:-.5,y:-.5},2,1), {x:0,y:0});
  assert.deepEqual(centerPan(.5,.5,2), {x:-.5,y:-.5});
  assert.deepEqual(projectBox([100,200,300,400],{x:-.5,y:0},2), [200,0,600,300]);
});
