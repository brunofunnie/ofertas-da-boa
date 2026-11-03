const hasPrices = run => run.products.length > 0;
// Aba aberta por padrão: a leitura mais recente com preços; falhas nunca escondem a lista.
export const defaultRun = runs => runs.find(hasPrices) || runs[0];
export function groupExtractions(runs) {
  const images = new Map();
  for (const run of runs) {
    const key = `${run.store}|${run.image_hash}`;
    if (!images.has(key)) images.set(key, {key, store:run.store, source:run.source, runs:[]});
    images.get(key).runs.push(run);
  }
  const byStore = list => {
    const stores = new Map();
    for (const image of list) { if (!stores.has(image.store)) stores.set(image.store, {store:image.store, images:[]}); stores.get(image.store).images.push(image); }
    return [...stores.values()];
  };
  const all = [...images.values()], priced = all.filter(image => image.runs.some(hasPrices));
  return {priced:byStore(priced), empty:byStore(all.filter(image => !priced.includes(image))), pricedCount:priced.length, emptyCount:all.length - priced.length};
}
const dayFormat = new Intl.DateTimeFormat('en-CA', {timeZone:'America/Sao_Paulo', year:'numeric', month:'2-digit', day:'2-digit'});
const imageKey = run => `${run.store}|${run.image_hash}`;
export const today = (now = new Date()) => dayFormat.format(now);
export const isDay = value => /^\d{4}-\d{2}-\d{2}$/.test(value) && !Number.isNaN(Date.parse(value));
export const readingDay = created_at => dayFormat.format(new Date(`${created_at.replace(' ', 'T')}Z`));
// Mantém todas as leituras da imagem para as abas continuarem comparáveis, mesmo as de outros dias.
export function runsOfDay(runs, day) {
  const images = new Set(runs.filter(run => readingDay(run.created_at) === day).map(imageKey));
  return runs.filter(run => images.has(imageKey(run)));
}
export function imagesPerDay(runs) {
  const days = new Map();
  for (const run of runs) { const day = readingDay(run.created_at); if (!days.has(day)) days.set(day, new Set()); days.get(day).add(imageKey(run)); }
  return new Map([...days].map(([day, images]) => [day, images.size]));
}
export function monthGrid(month) {
  const [year, index] = month.split('-').map(Number);
  const length = new Date(Date.UTC(year, index, 0)).getUTCDate();
  return {blanks:new Date(Date.UTC(year, index - 1, 1)).getUTCDay(), days:Array.from({length}, (_, i) => `${month}-${String(i + 1).padStart(2, '0')}`)};
}
export function shiftMonth(month, delta) {
  const [year, index] = month.split('-').map(Number);
  return new Date(Date.UTC(year, index - 1 + delta, 1)).toISOString().slice(0, 7);
}
// Janela de zoom: pan e caixas em frações da janela. A imagem pode sair até meia janela além da borda.
const limit = (value, min, max) => Math.min(max, Math.max(min, value));
export const clampPan = ({x, y}, scale) => ({x:limit(x, .5 - scale, .5), y:limit(y, .5 - scale, .5)});
export const zoomPan = ({x, y}, from, to) => clampPan({x:.5 - (.5 - x) * to / from, y:.5 - (.5 - y) * to / from}, to);
export const centerPan = (u, v, scale) => clampPan({x:.5 - u * scale, y:.5 - v * scale}, scale);
export const projectBox = ([top, left, bottom, right], {x, y}, scale) => [top * scale + y * 1000, left * scale + x * 1000, bottom * scale + y * 1000, right * scale + x * 1000].map(value => limit(value, 0, 1000));
