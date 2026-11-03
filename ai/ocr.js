import {execFile} from 'node:child_process';

// OCR acerta a posição do texto, não os preços estilizados: os valores continuam vindo da IA, e daqui só sai onde o nome do produto está.
export function parseWords(tsv) {
  const rows = tsv.split('\n').slice(1).map(line => line.split('\t'));
  const page = rows.find(row => row[0] === '1');
  if (!page) return [];
  const width = Number(page[8]), height = Number(page[9]);
  return rows.filter(row => row[0] === '5' && Number(row[10]) >= 40 && row[11]?.trim()).map(row => {
    const [left, top, w, h] = row.slice(6, 10).map(Number);
    return {text:row[11].trim(), box:[top / height, left / width, (top + h) / height, (left + w) / width].map(value => Math.round(value * 1000))};
  });
}
export function ocrWords(bytes) {
  return new Promise((resolve, reject) => {
    const child = execFile('tesseract', ['stdin', 'stdout', '-l', 'por', '--psm', '11', '-c', 'tessedit_create_tsv=1'], {timeout:60000, maxBuffer:32 * 1024 * 1024, env:{...process.env, OMP_THREAD_LIMIT:'1'}}, (error, stdout) => error ? reject(error) : resolve(parseWords(stdout)));
    child.stdin.on('error', () => {});
    child.stdin.end(bytes);
  });
}
const normalize = text => text.normalize('NFD').replace(/[^a-zA-Z0-9]/g, '').toLowerCase();
function distance(a, b) {
  let row = Array.from({length:b.length + 1}, (_, index) => index);
  for (let i = 1; i <= a.length; i++) {
    const next = [i];
    for (let j = 1; j <= b.length; j++) next[j] = Math.min(row[j] + 1, next[j - 1] + 1, row[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
    row = next;
  }
  return row[b.length];
}
const similar = (a, b) => a === b || (Math.min(a.length, b.length) >= 5 && Math.abs(a.length - b.length) <= 2 && distance(a, b) <= (a.length >= 8 ? 2 : 1));
const center = ([top, left, bottom, right]) => [(top + bottom) / 2, (left + right) / 2];
const gap = (a, b) => { const [y1, x1] = center(a), [y2, x2] = center(b); return Math.hypot(y1 - y2, x1 - x2); };
const reachX = 160;
// Junta as palavras do nome que estão próximas; nomes repetidos no folheto ficam com o grupo mais perto da caixa da IA.
export function locateName(name, words, aiBox) {
  const tokens = [...new Set(name.split(/\s+/).map(normalize).filter(token => token.length >= 2))];
  const matches = tokens.map(token => words.filter(word => similar(token, word.norm ??= normalize(word.text))));
  const needed = tokens.length === 1 ? 1 : Math.max(2, Math.ceil(tokens.length * .6));
  if (tokens.length === 1 && tokens[0].length < 4) return null;
  let best = null;
  for (const seed of matches.flat()) {
    const [seedY, seedX] = center(seed.box), reachY = (seed.box[2] - seed.box[0]) * 6;
    const near = word => { const [y, x] = center(word.box); return Math.abs(y - seedY) <= reachY && Math.abs(x - seedX) <= reachX; };
    const picked = matches.map(list => list.filter(near).sort((a, b) => gap(a.box, seed.box) - gap(b.box, seed.box))[0]).filter(Boolean);
    if (picked.length < needed) continue;
    const box = [Math.min(...picked.map(word => word.box[0])), Math.min(...picked.map(word => word.box[1])), Math.max(...picked.map(word => word.box[2])), Math.max(...picked.map(word => word.box[3]))];
    const away = aiBox ? gap(box, aiBox) : 0;
    if (!best || picked.length > best.score || (picked.length === best.score && away < best.away)) best = {box, score:picked.length, away};
  }
  return best?.box || null;
}
// Sem casamento, a caixa da IA continua valendo.
export const refineBoxes = (products, words) => words?.length ? products.map(product => ({...product, box:locateName(product.name, words, product.box) || product.box})) : products;
